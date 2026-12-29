"""HTTP routes of the Mplas GitHub workflow (T008/T009, USER D135).

Every route needs the session header and DesMou's exact Origin like every private API. GitHub is
called only from here (the page keeps ``connect-src 'self'``), only after the person's explicit
action, and only towards GitHub's hosts (desmou.workflow.github). The token never reaches the page.

A submission is two explicit steps: the preview lists every file that would become public and
the warnings, and "Prepare" stores the fingerprint of exactly those files in the outbox; "Send"
builds the package again and sends only if it is still the same (else 409: preview again). The
review side reads the pull requests, their reviews and the roles file from GitHub and shows what
counts (``model.evaluate``); a review from DesMou is pinned to the head commit the person saw.
"""
import hashlib
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import urllib.parse
from pathlib import Path

from desmou import legacy
from desmou.api import offline
from desmou.documents import Documents, IMAGE_MAGIC
from desmou.library import Library, RevisionConflict, default_root
from desmou.portable import pairs, reject
from desmou.workflow import board, forum, github, key as keys, model, package, published, qr, sandbox
from desmou.workflow.auth import Credentials, DeviceLogin, token_link, valid_client_id, valid_token
from desmou.workflow.github import Client, GitHubError, Waiting
from desmou.workflow.store import OUTBOX_ID, validate_config
from desmou.workflow import study

POSTS = ('/api/workflow/focus', '/api/github/status', '/api/github/config', '/api/github/login/start', '/api/github/login/state', '/api/github/login/cancel',
         '/api/github/token', '/api/github/logout', '/api/github/open',
         '/api/workflow/preview', '/api/workflow/prepare', '/api/workflow/outbox', '/api/workflow/send', '/api/workflow/discard',
         '/api/workflow/route', '/api/workflow/pulls', '/api/workflow/pull', '/api/workflow/pull/open',
         '/api/workflow/published', '/api/workflow/published/open', '/api/workflow/review', '/api/workflow/merge', '/api/workflow/key',
         '/api/workflow/verify', '/api/workflow/forum', '/api/workflow/pdf/remove', '/api/workflow/kit', '/api/workflow/qr', '/api/workflow/board', '/api/workflow/board/open',
         '/api/workflow/offline', '/api/workflow/study/open', '/api/workflow/study/variant', '/api/workflow/study/matches',
         '/api/workflow/study/page',
         '/api/workflow/study/statement', '/api/workflow/study/release',
         '/api/workflow/study/recent', '/api/workflow/study/reconnect',
         '/api/workflow/study/drafts', '/api/workflow/study/draft', '/api/workflow/study/history',
         '/api/workflow/study/read', '/api/workflow/study/edit', '/api/workflow/study/note', '/api/workflow/study/attempt',
         '/api/workflow/study/search', '/api/workflow/study/document', '/api/workflow/study/notes')
PDF_ROUTE = '/api/workflow/pdf'
STATEMENT_ROUTE = '/api/workflow/study/statement/file'
LIMIT = 65536
# D393 (USER 08/12/2026 18:07-18:08: «να είναι έτοιμο και να μπορώ επίσης να κάνω sign in», «σκοπός είναι να μπαίνει κάποιος βρε και να μπορεί να κάνει
# τη δουλειά του»): the sandbox, its GitHub App and the App's public name ship with DesMou, so that a person opens the screen and signs in without
# typing anything. The Client ID is public (no secret, no private key exists for this App: device code only). A field the person leaves empty, or saves
# empty, means «not set» and takes these values; a value they save replaces them.
SANDBOX_REPO = 'desmou-sandbox/desmou-solutions-sandbox'
SANDBOX_CLIENT_ID = 'Iv23liETx4vwbWzeFHz3'
SANDBOX_APP = 'desmou-sandbox-desmou-sandbox'
DEFAULT_CONFIG = {'repo': SANDBOX_REPO, 'client_id': SANDBOX_CLIENT_ID, 'app': SANDBOX_APP, 'window': 'browser', 'keep_signin': False}
MAX_PULLS = 30
# The owner's sandbox setup pages (DESMOU_SANDBOX_SETUP.md, D143): fixed addresses, pre-filled with
# the configured repository; the page sends only the kind.
SETUP_PAGES = ('new-org', 'new-repo', 'upload', 'rulesets', 'new-app', 'new-app-personal', 'apps', 'people',
               'collaborators', 'repo', 'fork')
HOMEPAGE = 'https://github.com/ThanosZr/DesMou'
APP_NAME_MAX = 34  # GitHub App names
# D407 (USER 09/12/2026, D406 (a)): the solutions repository on the course pages. The last board is kept on this device
# (public data only: what the repository shows to anyone) so that opening a course page costs no call; a refresh reads
# the tree, the list of pull requests and, per pull request that changed since, its reviews, files and roles. GitHub's
# count is respected: no detail is read once fewer than BOARD_RESERVE calls are left (those are kept for opening files),
# and at most BOARD_DETAILS pull requests are read again per refresh; the rest are said to be waiting.
BOARD_FILE = 'board.json'
BOARD_SCHEMA = 'desmou-board-v1'
BOARD_RESERVE = 8
BOARD_DETAILS = 60
BOARD_ROLES = 32           # roles files kept by the commit they were read at
BOARD_MAX_BYTES = 8 * 1024 * 1024


def setup_page(web, what, repo):
    """The address of a sandbox setup page, or None when it needs the repository and none is set.
    The GitHub App goes under the organization that owns the repository (an owner-only App can be
    installed only on its own account, D142); new-app-personal is for a personal account's sandbox.
    Device Flow cannot be pre-filled (GitHub has no parameter for it): the guide says to tick it."""
    from urllib.parse import quote, urlencode
    owner, name = repo.split('/') if repo else ('', '')
    if what == 'new-org':
        return web + '/account/organizations/new?plan=free'
    if what == 'new-repo':
        query = {'name': name or 'desmou-solutions-sandbox', 'visibility': 'public'}
        if owner:
            query['owner'] = owner
        return web + '/new?' + urlencode(query, quote_via=quote)
    if what in ('new-app', 'new-app-personal'):
        if not owner and what == 'new-app':
            return None
        label = 'DesMou Sandbox (%s)' % owner if owner else 'DesMou Sandbox'
        query = {'name': label if len(label) <= APP_NAME_MAX else 'DesMou Sandbox', 'url': HOMEPAGE, 'public': 'false',
                 'webhook_active': 'false', 'contents': 'write', 'pull_requests': 'write'}
        base = '/organizations/%s/settings/apps/new' % quote(owner) if what == 'new-app' else '/settings/apps/new'
        return web + base + '?' + urlencode(query, quote_via=quote)
    if not repo:
        return None
    return web + {'upload': '/%s/upload/main' % repo, 'rulesets': '/%s/settings/rules' % repo,
                  'collaborators': '/%s/settings/access' % repo, 'repo': '/' + repo, 'fork': '/%s/fork' % repo,
                  'apps': '/organizations/%s/settings/apps' % quote(owner), 'people': '/orgs/%s/people' % quote(owner)}[what]


class Problem(Exception):
    """A refusal with a reason the page shows (our own text or GitHub's short message)."""

    def __init__(self, status, reason, details=None):
        super().__init__(reason)
        self.status, self.reason, self.details = status, reason, details


def sign_in_refusal(error):
    """(status, reason) of a refused device code request. GitHub's documentation lists
    device_flow_disabled and incorrect_client_credentials without saying which step returns
    them, so the start reads them as the poll does (auth.device_poll)."""
    if error.reason == 'device_flow_disabled':
        return 409, 'the App has no device flow (owner: enable it)'
    if error.reason == 'incorrect_client_credentials' or error.status in (401, 404):
        return 409, 'wrong client ID'
    if error.status == 0:
        return 502, error.reason
    return 502, 'GitHub refused the sign-in (%s)' % str(error.reason)[:80]


class WorkflowAPI:
    def __init__(self, root=None, documents=None, settings=None, credentials=None):
        self.root = Path(root) if root is not None else default_root()
        self.documents = documents if documents is not None else Documents(self.root)
        self.settings = settings
        self.credentials = credentials if credentials is not None else Credentials()
        self.lock = threading.RLock()
        self.login = None
        self._library = None
        self.demo = False
        self.open_link = None      # set by the server: opens an address in the system browser
        self.open_window = None    # set by the server: (url, keep) -> opens the GitHub window, or None
        self.revealer = None       # set by the server: opens a folder in the file manager
        self.community = None      # set by the server: the bounded cache of PDFs opened from other people's solutions
        self._statement_lock = threading.Lock()
        self._statements = {}    # at most four temporary, verified PDFs. No paths or original file names.
        self._published = None     # the last listing: {repo, branch, tree, truncated, exams, files}
        self._branches = {}        # D404: a repository's default branch, read once per session (one call less per press)
        self._board = None         # D407: the last board (also kept in <root>/community/board.json)
        self.copies = offline.ReadingCopies(self.root)
        self._board_refresh = threading.Lock()
        self._board_done = 0.0     # D407: when the last refresh ended (monotonic): a press made while it read gets its result
        self._catalogue = None     # D407: (public snapshot id, catalogue) to name the course of an exam folder
        self.http = None           # tests may inject a transport
        from desmou.api.focus import Focus
        from desmou.api.rehearsal import PracticeRoutes
        self.focus = Focus(self)
        self.focus_routes = PracticeRoutes(self.focus)
        self.poll_interval = None  # tests against the fake GitHub only

    @property
    def library(self):
        if self._library is None:
            self._library = Library(self.root)
        return self._library

    # ------------------------------------------------------------ configuration
    def config(self):
        row = self.library.get('github', 'current')
        if row is None or row.value is None:
            return dict(DEFAULT_CONFIG), row.revision if row else None
        saved = {'app': '', **row.value}  # a record kept before the App's name existed has none
        for key in ('repo', 'client_id', 'app'):
            if not saved.get(key):
                saved[key] = DEFAULT_CONFIG[key]
        return saved, row.revision

    def set_config(self, request):
        if type(request) is not dict or set(request) != {'value', 'expected'}:
            raise ValueError('invalid request')
        value = {'app': '', **validate_config('current', request['value'])}
        with self.lock:
            previous = self.config()[0]['repo']
            row = self.library.save('github', 'current', value, request['expected'])
            if previous != (value['repo'] or DEFAULT_CONFIG['repo']):
                self._board = self._published = None
                self._board_done = 0.0
        return {'value': row.value, 'revision': row.revision}

    def _repo(self):
        repo = self.config()[0]['repo']
        if not repo:
            raise Problem(409, 'no sandbox repository set (GitHub workflow → Settings)')
        return repo

    def client(self, required=True):
        try:
            token = self.credentials.token(self.http)
        except GitHubError:
            token = None
        if token is None and required:
            raise Problem(401, 'sign in to GitHub first')
        return Client(token, self.http)

    def status(self):
        value, revision = self.config()
        with self.lock:
            login = self.login.state() if self.login else None
        return {'demo': self.demo, 'config': value, 'revision': revision, 'account': self.credentials.public(), 'login': login,
                'window': self.open_window is not None, 'rate': self._rate()}

    def _rate(self, client=None):
        """D404: what GitHub last said is left of this kind of reading (None before any answer)."""
        token = self.credentials.stored_access() if client is None else client.token  # the status never refreshes a token (no network)
        value = github.rate(token)
        if value is not None:
            value['signed_in'] = bool(token)
        return value

    # ------------------------------------------------------------ sign-in
    def login_start(self):
        client_id = self.config()[0]['client_id']
        if not valid_client_id(client_id):
            raise Problem(409, "no GitHub App client ID set (the owner's App, GitHub workflow → Settings)")
        with self.lock:
            if self.login:
                self.login.cancel()
                self.login = None
        # The device code request is made outside the lock (up to the 25 s timeout), and a
        # refusal is a reason for the page, not an escaped exception (checks of T008, D152).
        try:
            login = DeviceLogin(client_id, lambda token: self._store(token, 'app', client_id), http=self.http,
                                poll_interval=self.poll_interval)
        except GitHubError as e:
            raise Problem(*sign_in_refusal(e))
        with self.lock:
            if self.login:  # another start meanwhile: the newer one stays
                self.login.cancel()
            self.login = login
            return login.state()

    def _store(self, token, method, client_id=None):
        login = Client(token['access'], self.http).user()['login']
        if not model.valid_login(login):
            raise GitHubError(0, 'unexpected account')
        self.credentials.set({'method': method, 'client_id': client_id, 'login': login, **token})

    def login_state(self):
        with self.lock:
            return self.login.state() if self.login else None

    def login_cancel(self):
        with self.lock:
            if self.login:
                self.login.cancel()
                self.login = None
        return {'cancelled': True}

    def set_token(self, token):
        if not valid_token(token):
            raise Problem(400, 'this is not a GitHub token (it starts with github_pat_)')
        try:
            self._store({'access': token, 'refresh': None, 'expires_at': None, 'refresh_expires_at': None}, 'token')
        except GitHubError as e:
            raise Problem(400, 'GitHub refused the token (%s)' % e.reason)
        return self.credentials.public()

    def logout(self):
        self.login_cancel()
        self.credentials.clear()
        return self.credentials.public()

    def open(self, request):
        """Open a fixed kind of GitHub page; the page never sends an address."""
        what = request.get('what')
        _, web = github.bases()
        config = self.config()[0]
        repo = config['repo']
        if what == 'device':
            url = web + '/login/device'
        elif what == 'token':
            url = token_link(repo.split('/')[0] if repo else '')
        elif what == 'install':
            # The App's own page, where the person installs it on their fork (the owner gives the App's name: it is in github.com/apps/<name>).
            if not config.get('app'):
                raise Problem(409, "the GitHub App's name is not set (GitHub workflow → Settings; the owner gives it)")
            url = '%s/apps/%s/installations/new' % (web, config['app'])
        elif what in SETUP_PAGES:
            url = setup_page(web, what, repo)
            if url is None:
                raise Problem(409, 'no sandbox repository set (GitHub workflow → Settings)')
        elif what == 'pull' and repo and type(request.get('number')) is int and 0 < request['number'] < 10 ** 9:
            url = '%s/%s/pull/%d' % (web, repo, request['number'])
        elif what == 'folder' and repo and type(request.get('path')) is str:
            # A published exam folder, only one of the last listing (the page never sends an address).
            last = self._last_listing(repo)
            if not last or last['repo'] != repo or request['path'] not in {e['folder'] for e in last['exams']}:
                raise Problem(404, 'that folder is not in the last list')
            url = '%s/%s/tree/%s/%s' % (web, repo, urllib.parse.quote(last['branch'], safe='/'), urllib.parse.quote(request['path'], safe='/'))
        elif what == 'file' and repo and type(request.get('path')) is str:
            # D404: a statement or solution of the last list on GitHub's own page (one too large to open here).
            last = self._last_listing(repo)
            if not last or last['repo'] != repo or request['path'] not in last['files']:
                raise Problem(404, 'that file is not in the last list')
            url = '%s/%s/blob/%s/%s' % (web, repo, urllib.parse.quote(last['branch'], safe='/'), urllib.parse.quote(request['path'], safe='/'))
        else:
            raise ValueError('invalid page')
        if config['window'] == 'app' and self.open_window is not None:
            started = self.open_window(url, config['keep_signin'])
            if started is not None:  # None: no Chromium known (e.g. --browser): the system browser instead
                return {'opened': True, 'where': 'window', 'url': url, 'window': started}
        if self.open_link is None:
            raise Problem(503, 'no browser opener')
        if self.open_link(url) is False:
            raise Problem(503, 'no browser opener')
        return {'opened': True, 'where': 'browser', 'url': url}

    # ------------------------------------------------------------ submissions
    def _license(self):
        try:
            return self.settings.read()['value']['contribution']['license'] if self.settings else 'CC-BY-SA-4.0'
        except (KeyError, TypeError, ValueError):
            return 'CC-BY-SA-4.0'

    def _parts(self, doc_id):
        """(record value, [{path, data}], pdf bytes|None, pdf kind, stale)."""
        docs = self.documents
        with docs.lock:
            row = docs._record(doc_id)
            folder = docs._dir(doc_id)
            value = docs._value(row)
            entries, _ = docs.entries(folder)
            stem = value['main'].rsplit('.', 1)[0]
            files, newest = [], 0.0
            for e in entries:
                if e['path'] == stem + '.pdf' or e['kind'] == 'other':
                    continue
                path = folder.joinpath(*e['path'].split('/'))
                if path.is_symlink():
                    continue
                files.append({'path': e['path'], 'data': path.read_bytes()})
                newest = max(newest, path.stat().st_mtime)
            keep = legacy.hidden(folder)
            chosen, compiled = keep / 'submission.pdf', keep / 'last.pdf'
            pdf, kind, stale = None, None, False
            if chosen.is_file() and not chosen.is_symlink():
                pdf, kind = chosen.read_bytes(), 'chosen'
                stale = chosen.stat().st_mtime < newest
            elif value['format'] == 'latex' and compiled.is_file() and not compiled.is_symlink():
                pdf, kind = compiled.read_bytes(), 'compiled'
                stale = compiled.stat().st_mtime < newest
        return value, files, pdf, kind, stale

    def _build(self, doc_id, folder, license_id):
        value, files, pdf, kind, stale = self._parts(doc_id)
        statement = value.get('statement')
        public = None if statement is None else 'path' in statement
        built = package.build(value, files, pdf, folder, license_id, client='DesMou', pdf_stale=stale, statement_public=public)
        return built, kind

    def upload_pdf(self, doc_id, data):
        """The PDF of a Markdown solution (printed with Print / PDF and chosen by the person)."""
        if not data.startswith(b'%PDF-') or len(data) > package.MAX_FILE:
            raise Problem(400, 'choose a PDF file of at most 10 MiB')
        docs = self.documents
        with docs.lock:
            docs._record(doc_id)
            keep = legacy.hidden(docs._dir(doc_id))
            if keep.is_symlink():
                raise ValueError('unsafe folder')
            keep.mkdir(mode=0o700, exist_ok=True)
            part = keep / ('.submission.%s.part' % secrets.token_hex(6))
            fd = os.open(part, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0), 0o600)
            with os.fdopen(fd, 'wb') as out:
                out.write(data)
                out.flush()
                os.fsync(out.fileno())
            os.replace(part, keep / 'submission.pdf')
        return {'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data)}

    def remove_pdf(self, request):
        if type(request) is not dict or set(request) != {'doc'}:
            raise ValueError('invalid request')
        docs = self.documents
        with docs.lock:
            row = docs._record(request['doc'])
            if row.value['format'] != 'markdown':
                raise ValueError('only Markdown solutions can remove their PDF')
            keep = legacy.hidden(docs._dir(request['doc']))
            if keep.is_symlink():
                raise ValueError('unsafe folder')
            (keep / 'submission.pdf').unlink(missing_ok=True)
        return {'removed': True}

    def preview(self, request):
        if type(request) is not dict or set(request) != {'doc', 'folder', 'license'}:
            raise ValueError('invalid request')
        license_id = request['license'] or self._license()
        repo = self.config()[0]['repo']
        try:
            built, kind = self._build(request['doc'], request['folder'], license_id)
        except package.Refused as e:
            return {'ok': False, 'problems': e.problems, 'repo': repo, 'license': license_id}
        return {'ok': True, 'repo': repo, 'license': license_id, 'pdf': kind, **package.preview(built)}

    def _outbox(self, sub_id):
        if type(sub_id) is not str or not OUTBOX_ID.fullmatch(sub_id):
            raise ValueError('invalid submission')
        row = self.library.get('outbox', sub_id)
        if row is None or row.value is None:
            raise KeyError('no such submission')
        return row

    def prepare(self, request):
        """Store the consented package's fingerprint; `id` (optional) updates a submission."""
        if type(request) is not dict or not {'doc', 'folder', 'license', 'fingerprint'} <= set(request) <= {'doc', 'folder', 'license', 'fingerprint', 'id'}:
            raise ValueError('invalid request')
        repo = self._repo()
        try:
            built, _ = self._build(request['doc'], request['folder'], request['license'])
        except package.Refused as e:
            raise Problem(400, 'the package cannot be sent', e.problems)
        fp = package.fingerprint(built)
        if fp != request['fingerprint']:
            raise Problem(409, 'the files changed since the preview; look at the preview again')
        files = [{'path': f['path'], 'size': f['size'], 'sha256': f['sha256']} for f in built['files']]
        with self.lock:
            if request.get('id'):
                row = self._outbox(request['id'])
                old = row.value
                if old['doc_id'] != request['doc'] or old['repo'] != repo:
                    raise ValueError('another document or repository')
                now = {f['path'] for f in files}
                # Paths of the version on GitHub that the new one no longer has (removed on send).
                gone = sorted(({f['path'] for f in old['files']} | set(old['previous'])) - now) if old['pull'] else []
                value = {**old, 'state': 'prepared', 'folder': built['folder'], 'base': built['base'], 'license': request['license'], 'title': built['title'],
                         'fingerprint': fp, 'files': files, 'previous': gone}
                sub_id, expected = request['id'], row.revision
            else:
                sub_id, expected = 'sub-' + secrets.token_hex(6), None
                value = {'doc_id': request['doc'], 'repo': repo, 'folder': built['folder'], 'base': built['base'],
                         'branch': 'submissions/' + sub_id[4:], 'license': request['license'], 'title': built['title'], 'fingerprint': fp,
                         'files': files, 'created': int(time.time()), 'state': 'prepared', 'pull': None, 'sent_at': None, 'previous': []}
            saved = self.library.save('outbox', sub_id, value, expected)
        return {'id': sub_id, 'revision': saved.revision, 'value': saved.value}

    def outbox(self):
        titles = {d['id']: d['title'] for d in self.documents.list()['documents']}
        return {'items': [{'id': r.entity_id, 'revision': r.revision, **r.value, 'doc_title': titles.get(r.value['doc_id'])}
                          for r in self.library.list('outbox')]}

    def send(self, request):
        if type(request) is not dict or set(request) != {'id', 'fingerprint'}:
            raise ValueError('invalid request')
        row = self._outbox(request['id'])
        v = row.value
        if v['repo'] != self._repo():
            raise Problem(409, 'the sandbox repository changed since this was prepared; prepare it again')
        try:
            built, _ = self._build(v['doc_id'], v['folder'], v['license'])
        except package.Refused as e:
            raise Problem(400, 'the package cannot be sent', e.problems)
        if package.fingerprint(built) != v['fingerprint'] or request['fingerprint'] != v['fingerprint']:
            raise Problem(409, 'the files changed since "Prepare"; look at the preview again')
        client = self.client()
        message = '%s\n\n%s/%s · %s · DesMou' % (built['title'], built['folder'], built['base'], v['license'])
        try:
            # An update goes where the first version went (a fork, if it went through one).
            result = github.submit(client, v['repo'], built, v['branch'], message, previous=v['previous'], fork_ok=self._app_signin(),
                                   fork=(v['pull'] or {}).get('fork'))
        except Waiting as e:  # a step only the person can do: the page shows it; sending again continues
            raise Problem(409, e.reason, {'step': e.step, 'fork': e.fork})
        except GitHubError as e:
            raise Problem(502 if e.status == 0 else 409 if e.status in (409, 422) else 403 if e.status in (401, 403, 404) else 502, e.reason)
        pull = result['pull']
        value = {**v, 'state': 'sent', 'pull': {'number': pull['number'], 'url': pull['url'], 'commit': result['commit'],
                                                **({'fork': result['fork']} if result['fork'] else {})},
                 'sent_at': int(time.time()), 'previous': []}
        with self.lock:
            saved = self.library.save('outbox', request['id'], value, row.revision)
        return {'id': request['id'], 'revision': saved.revision, 'pull': pull, 'created': result['created'], 'unchanged': result['unchanged'],
                'fork': result['fork']}

    def _app_signin(self):
        """The fork route needs the GitHub App's user token (the device code sign-in): it alone can list where the App reaches."""
        return self.credentials.public().get('method') == 'app'

    def route(self):
        """How the signed-in person would submit now (reads only): in the sandbox itself (a role), or through their fork, and
        which step is still theirs (make the fork, install the App on it). The page asks while it waits, so the steps tick themselves."""
        repo, client = self._repo(), self.client()
        state = self._gh(github.route, client, repo, self._app_signin())
        return {'route': state['route'], 'step': state['step'], 'fork': state['fork'], 'login': state['login'], 'app': bool(self.config()[0].get('app'))}

    def discard(self, request):
        row = self._outbox(request.get('id'))
        with self.lock:
            self.library.save('outbox', row.entity_id, None, row.revision)
        return {'discarded': row.entity_id}

    # ------------------------------------------------------------ review side
    def _gh(self, call, *args):
        try:
            return call(*args)
        except GitHubError as e:
            raise _problem(e)

    def _detail(self, client, repo, number):
        pr = self._gh(client.pull, repo, number)
        reviews = self._gh(client.reviews, repo, number)
        files = self._gh(client.files, repo, number)
        try:
            roles = client.roles(repo, pr['base_sha'])
        except ValueError as e:
            raise Problem(409, str(e))
        except GitHubError as e:
            raise Problem(502, e.reason)
        result = model.evaluate(pr, reviews, roles)
        me = self.credentials.public().get('login')
        mine = model.roles_of(roles, me) if me else []
        out = {'pull': pr, 'reviews': reviews, 'files': files, 'roles': roles, 'evaluation': result, 'me': me, 'my_roles': mine,
               'markdowns': board.pull_markdowns(files, board.pull_folder(files)), 'key': None}
        if result['ready'] or (pr['merged'] and result['coordinator'] and not result['missing']['reviewers'] and not result['blocking']):
            k = keys.compute(repo, number, pr['head'], keys.content_hash(files), result['coordinator'])
            out['key'] = {'key': k, 'line': keys.line(k, repo, number, pr['head'])}
        return out

    def pulls(self):
        repo = self._repo()
        client = self.client(required=False)
        items = self._gh(client.pulls, repo, 'open')[:MAX_PULLS]
        out = []
        roles = None
        for pr in items:
            if not pr['head_ref'].startswith(sandbox.BRANCH_PREFIX):
                continue
            if roles is None:
                try:
                    roles = client.roles(repo, pr['base_sha'])
                except (ValueError, GitHubError) as e:
                    raise Problem(409, str(e))
            out.append({'pull': pr, 'evaluation': model.evaluate(pr, self._gh(client.reviews, repo, pr['number']), roles)})
        return {'repo': repo, 'items': out, 'me': self.credentials.public().get('login'), 'rate': self._rate(client)}

    def published(self):
        """USER 08/12/2026: what other people have published in the sandbox repository, from GitHub's tree of the default
        branch (public: no sign-in needed). One call per press (D404): the default branch is read once per session, then the
        whole tree of that branch; only its parsing is skipped when the tree id did not change."""
        repo = self._repo()
        client = self.client(required=False)
        with self.lock:
            last, branch = self._published, self._branches.get(repo)
        try:
            listing = client.listing(repo, branch) if branch else None
        except GitHubError as e:
            if e.status != 404:
                raise _problem(e)
            listing = None  # the default branch was renamed or deleted: read it again
        if listing is None:
            info = self._gh(client.repo, repo)
            branch = info.get('default_branch') if type(info) is dict else None
            if type(branch) is not str or not branch:
                raise Problem(502, 'unexpected answer')
            listing = self._gh(client.listing, repo, branch)
            with self.lock:
                self._branches[repo] = branch
        if last and last['repo'] == repo and last['branch'] == branch and last['tree'] == listing['sha'] and last['truncated'] == listing['truncated']:
            exams, files = last['exams'], last['files']
        else:
            try:
                exams = published.parse(listing['entries'])
            except ValueError as e:
                raise Problem(502, str(e))
            # Every file a button opens: the solutions and the statements (D404: D401 listed only the solutions here, so
            # «Θέμα» always answered «not in the repository any more»).
            files = {s['path']: s for e in exams for s in published.exam_files(e)}
            last = {'repo': repo, 'branch': branch, 'tree': listing['sha'], 'truncated': listing['truncated'], 'exams': exams, 'files': files}
            with self.lock:
                self._published = last
        return {'repo': repo, 'branch': branch, 'tree': last['tree'], 'truncated': last['truncated'], 'exams': exams,
                'count': sum(len(e['solutions']) for e in exams), 'me': self.credentials.public().get('login'),
                'max_pdf': published.MAX_PDF, 'rate': self._rate(client)}

    @staticmethod
    def _open_request(request, required):
        if (type(request) is not dict or not required <= set(request) <= required | {'sha', 'figure'}
                or type(request['path']) is not str
                or ('sha' in request and (type(request['sha']) is not str or not model.SHA1.fullmatch(request['sha'])))
                or ('figure' in request and (type(request['figure']) is not str or 'sha' not in request))):
            raise ValueError('invalid request')

    def _read_blob(self, repo, item, limit, too_large):
        if item['size'] > limit:
            raise Problem(413, too_large)
        client = self.client(required=False)
        try:
            return self._gh(client.blob_bytes, repo, item['sha'], limit)
        except ValueError as e:
            raise Problem(502, str(e))
        except Problem as e:
            if e.reason in ('unexpected blob', 'response too large'):
                raise Problem(413, too_large)
            raise

    @staticmethod
    def _figure_files(item):
        root = item['path'].rsplit('/', 1)[0] + '/'
        return [(f['path'][len(root):], f['sha']) for f in published.figure_files(item)
                if f['path'].startswith(root)]

    def _open_file(self, repo, item, request, *, study_source=False, complete=False):
        """Read a listed blob by identity, from the published tree or the reviewed head."""
        markdown = item.get('format') == 'markdown'
        if 'figure' in request:
            root = item['path'].rsplit('/', 1)[0] + '/'
            figure = next((f for f in published.figure_files(item) if f['path'] == root + request['figure']
                           and f['sha'] == request['sha']), None) if markdown else None
            if figure is None:
                raise Problem(404, 'that file is not in the last list')
            # Only published images from the checked listing. Never reuse PR attachments here.
            cache = self.community if 'number' not in request else None
            data = cache.listed_figure(figure['sha'], figure['size']) if cache else None
            if data is None and cache:
                data = self.copies.read(repo, figure)
            hit = data is not None
            if not hit:
                data = self._read_blob(repo, figure, package.MAX_FILE, 'the file is larger than 10 MiB: open it on GitHub')
            for magic, ext in IMAGE_MAGIC:
                if ext != '.pdf' and data.startswith(magic):
                    if cache and not hit and len(data) == figure['size']:
                        cache.keep_figure(figure['sha'], data)
                    return ('image/png' if ext == '.png' else 'image/jpeg'), data
            raise Problem(409, 'the figure is not a PNG or JPEG')
        if 'sha' in request and request['sha'] != item['sha']:
            raise Problem(409, 'the file changed; update the list and open it again')
        path = item['path']
        exam = ' · '.join(p.replace('_', ' ') for p in path.split('/')[:4])
        title = ('%s · %s' % (exam, item.get('name') or path.rsplit('/', 1)[1]))
        if 'number' in request:
            title += ' · #%d' % request['number']
        if markdown:
            cache = self.community if study_source else None
            data = cache.listed_source(item['sha'], item['size']) if cache else None
            if data is None and 'number' not in request:
                data = self.copies.read(repo, item)
            hit = data is not None
            if not hit:
                data = self._read_blob(repo, item, package.MAX_MARKDOWN, 'the Markdown solution is larger than 1 MiB')
            if study_source and len(data) != item['size']:
                raise Problem(409, 'the file changed; update the list and open it again')
            try:
                text = package.markdown_text(data)
            except ValueError as e:
                raise Problem(409, str(e))
            if cache and not hit:
                cache.keep_source(item['sha'], data)
            files = self._figure_files(item)
            with self.lock:
                kept = study.snapshot(self.library, repo, path, item['sha'], title[:255], text,
                                      int(time.time()), figures=files)
                saved = self.library.get('study_figures', kept['id']) if files or 'figures/' in text else None
            result = {'format': 'markdown', 'text': text, 'name': title[:255],
                      'repo': repo, 'path': path, 'sha': item['sha'], 'study': kept, 'figures': dict(files)}
            if files or (saved and saved.value):
                # The public reader uses this listing. Only exact original pairs
                # may be mounted beside the original private fields.
                allowed = saved.value['items'] if saved and saved.value else {}
                listed = study.figure_manifest(kept['id'], files)
                result['studyFigures'] = {name: blob for name, blob in files
                                          if listed and allowed.get(study.figure_slot(kept['id'], name)) == blob}
                result['imagesChanged'] = not listed or listed != allowed
                if result['imagesChanged']:
                    # Only the Markdown renderer knows which targets belong to
                    # the statement. Give it opaque original slots, never an old
                    # blob to fetch. A missing file in a PR is not a deletion.
                    if study_source or 'number' in request:
                        result['imageEvidence'] = {
                            'slots': sorted(allowed),
                            'complete': complete,
                            'valid': not files or bool(listed),
                        }
                if result['imagesChanged'] and listed and complete and study_source:
                    fingerprint = study.figure_set(listed)
                    other = self.library.get('study', study.variant_key(kept['id'], fingerprint))
                    result['variant'] = {'fingerprint': fingerprint, 'exists': bool(other and other.value),
                                         'revision': other.revision if other and other.value else None}
            return result
        if self.community is not None and 'number' not in request:
            cached = self.community.listed_pdf(item['sha'], item['size'], published.MAX_PDF)
            if cached:
                return {'file': cached, 'name': title[:255]}
        data = self.copies.read(repo, item) if 'number' not in request else None
        if data is None:
            data = self._read_blob(repo, item, published.MAX_PDF, 'the file is larger than 10 MiB: open it on GitHub')
        if self.community is None:
            raise Problem(503, 'not available')
        try:
            sha256 = self.community.keep(data)
        except ValueError:
            raise Problem(409, 'the file is not a PDF')
        return {'file': sha256, 'name': title[:255]}

    def _checked_listing(self, request):
        """Caller holds the workflow lock. Revalidate the original and the complete published set."""
        if (type(request['id']) is not str or not study.ID.fullmatch(request['id'])
                or type(request['expected']) is not str or type(request['fingerprint']) is not str
                or not re.fullmatch('[0-9a-f]{64}', request['fingerprint'])):
            raise ValueError('invalid study variant')
        row = self.library.get('study', request['id'])
        if not row or not row.value or row.revision != request['expected'] or 'figure_set' in row.value:
            raise RevisionConflict('study revision conflict')
        source = row.value
        repo = self._repo()
        listing = self._last_listing(repo) if repo.lower() == source['repo'].lower() else None
        item = listing['files'].get(source['path']) if listing and listing.get('truncated') is False else None
        if not item or item.get('format') != 'markdown' or item['sha'] != source['sha']:
            raise RevisionConflict('study listing changed')
        files = self._figure_files(item)
        items = study.figure_manifest(row.entity_id, files)
        pins = self.library.get('study_figures', row.entity_id)
        if (not items or study.figure_set(items) != request['fingerprint']
                or (pins and pins.value and pins.value['items'] == items)):
            raise RevisionConflict('study images changed')
        return source, files, items

    def study_variant(self, request):
        """Explicit selection from the same complete published listing. No network or field copy."""
        fields = {'id', 'expected', 'fingerprint'}
        if type(request) is not dict or set(request) not in (fields, fields | {'revision'}):
            raise ValueError('invalid study variant')
        with self.lock:
            source, _, items = self._checked_listing(request)
            if 'revision' in request:
                current = self.library.get('study', study.variant_key(request['id'], request['fingerprint']))
                if request['revision'] != (current.revision if current and current.value else None):
                    raise RevisionConflict('study variant changed')
            return study.variant(self.library, source, items, int(time.time()))

    def study_matches(self, request):
        """Local discovery and explicit read only. Never create or repair a missing study."""
        common = {'id', 'expected', 'fingerprint', 'slots'}
        # A distinct request shape prevents an older server from treating a
        # progress preview as permission to disclose the entire study.
        if type(request) is not dict or set(request) not in (
                common | {'before'}, common | {'match', 'revision'}, common | {'progress', 'revision'},
                common | {'original'}, (common - {'expected'}) | {'refresh'}):
            raise ValueError('invalid study match')
        if request.get('refresh', True) is not True or request.get('original', True) is not True:
            raise ValueError('invalid study selector')
        slots = request['slots']
        if (type(slots) is not list or not 1 <= len(slots) <= package.MAX_FILES
                or any(type(k) is not str or not re.fullmatch('[0-9a-f]{64}', k) for k in slots)
                or len(set(slots)) != len(slots)):
            raise ValueError('invalid statement slots')
        before = request.get('before')
        if before is not None and (type(before) is not int or not 0 < before < 2**63):
            raise ValueError('invalid study cursor')
        original, current = request['id'], request['fingerprint']
        with self.lock:
            # Only a summary refresh can re-anchor to the latest original
            # revision. No change of Markdown identity or public image set.
            if 'refresh' in request:
                if type(original) is not str or not study.ID.fullmatch(original):
                    raise ValueError('invalid study source')
                root = self.library.get('study', original)
                if not root or not root.value:
                    raise RevisionConflict('study removed')
                request = dict(request, expected=root.revision)
            source, files, items = self._checked_listing(request)
            if not set(slots).issubset(items):
                raise RevisionConflict('statement images changed')
            required = {slot: items[slot] for slot in slots}
            if 'refresh' in request:
                other = self.library.get('study', study.variant_key(original, current))
                return dict(study.statement_matches(self.library, original, required, current, None),
                            expected=root.revision, current=other.revision if other and other.value else None)
            if 'before' in request:
                return study.statement_matches(self.library, original, required, current, before)
            if 'original' in request:
                pins = self.library.get('study_figures', original)
                saved = pins.value['items'] if pins and pins.value else {}
                matched = {name: blob for name, blob in files if saved.get(study.figure_slot(original, name)) == blob}
                return {'study': {'id': original, 'revision': request['expected'], 'value': source},
                        'studyFigures': matched}
            match = request['progress'] if 'progress' in request else request['match']
            if (type(match) is not str or not re.fullmatch('[0-9a-f]{64}', match)
                    or type(request['revision']) is not str):
                raise ValueError('invalid study selection')
            ident = study.variant_key(original, match)
            pins = self.library.get('study_figures', ident)
            saved = pins.value['items'] if pins and pins.value else {}
            if not study.matches_statement(ident, original, saved, required, current):
                raise RevisionConflict('study images changed')
            row = self.library.get('study', ident)
            if (not row or not row.value or row.value.get('figure_set') != match
                    or row.revision != request['revision']):
                raise RevisionConflict('study revision conflict')
            if 'progress' in request:
                return {'revision': row.revision, 'completed': len(row.value.get('done', []))}
            # Even a caller omitting a slot cannot substitute a different image.
            matched = {name: blob for name, blob in files if saved.get(study.figure_slot(original, name)) == blob}
            return {'study': {'id': ident, 'revision': row.revision, 'value': row.value}, 'studyFigures': matched}

    def study_page(self, request):
        """Read or set one local bookmark without advancing the study or granting file access."""
        if (type(request) is not dict or set(request) not in ({'id', 'file'}, {'id', 'file', 'expected', 'value'})
                or type(request['id']) is not str or not study.ID.fullmatch(request['id'])
                or type(request['file']) is not str or not re.fullmatch(r'[0-9a-f]{64}', request['file'])):
            raise ValueError('invalid request')
        key = study.bookmark_key(request['id'], request['file'])
        with self.lock:
            source = self.library.get('study', request['id'])
            if source is None or source.value is None:
                raise KeyError('study')
            row = self.library.get('study_page', key)
            if 'value' in request:
                current = row.revision if row else None
                if request['expected'] != current:
                    raise RevisionConflict('bookmark changed')
                value = request['value']
                if value is not None and (type(value) is not dict or set(value) != {'page', 'zoom'}
                        or type(value['page']) is not int or not 1 <= value['page'] <= 100000
                        or type(value['zoom']) is not int or not 10 <= value['zoom'] <= 1000):
                    raise ValueError('invalid bookmark')
                if value != (row.value if row else None):
                    row = self.library.save('study_page', key, value, current)
            return {'revision': row.revision if row else None, 'value': row.value if row else None}

    def study_read(self, request):
        """A conflict needs only one current field. Keep the original full reader for compatibility."""
        if (type(request) is not dict or set(request) not in ({'id'}, {'id', 'field'}, {'id', 'field', 'expected'})
                or type(request['id']) is not str or not study.ID.fullmatch(request['id'])
                or ('expected' in request and type(request['expected']) is not str)):
            raise ValueError('invalid request')
        with self.lock:
            row = self.library.get('study', request['id'])
            if row is None or row.value is None:
                raise KeyError('study')
            if 'field' in request:
                field = request['field']
                if 'expected' in request and request['expected'] != row.revision:
                    raise RevisionConflict('study revision conflict')
                if field == 'done':
                    return {'revision': row.revision, 'done': row.value.get('done', [])}
                if field == 'attempt':
                    text = row.value.get('attempt', '')
                elif type(field) is int and 1 <= field <= row.value['lines']:
                    text = next((n['text'] for n in row.value['notes'] if n['line'] == field), '')
                else:
                    raise ValueError('invalid study field')
                return {'revision': row.revision, 'text': text}
            return {'id': row.entity_id, 'value': row.value, 'revision': row.revision,
                    **study.history(self.library, row.value)}

    def study_edit(self, request):
        """Continue one already disclosed field without sending other private fields back."""
        if (type(request) is not dict or set(request) != {'id', 'expected', 'field', 'text'}
                or type(request['id']) is not str or not study.ID.fullmatch(request['id'])
                or type(request['expected']) is not str):
            raise ValueError('invalid request')
        field, text = request['field'], request['text']
        draft = field == 'attempt'
        if ((not draft and type(field) is not int)
                or not study.valid_text(text, 12000 if draft else 4000) or not text.strip()):
            raise ValueError('invalid study edit')
        with self.lock:
            row = self.library.get('study', request['id'])
            if row is None or row.value is None:
                raise KeyError('study')
            if row.revision != request['expected']:
                raise RevisionConflict('study revision conflict')
            value = dict(row.value)
            if draft:
                if 'attempt' not in value:
                    raise KeyError('draft')
                value['attempt'] = text
            else:
                notes = list(value['notes'])
                index = next((i for i, n in enumerate(notes) if n['line'] == field), None)
                if index is None:
                    raise KeyError('note')
                text = text.strip()
                if text != notes[index]['text']:
                    notes[index] = dict(line=field, text=text, updated=int(time.time()))
                value['notes'] = notes
            if value != row.value:
                row = self.library.save('study', row.entity_id, value, row.revision)
            return {'revision': row.revision, 'text': text}

    def study_history(self, request):
        """Page by source identity from the local record, without returning any private text."""
        if (type(request) is not dict or set(request) != {'id', 'before'}
                or type(request['id']) is not str or not study.ID.fullmatch(request['id'])):
            raise ValueError('invalid request')
        with self.lock:
            return study.history(self.library, request['id'], before=request['before'], details=True)

    def study_attempt(self, request):
        """One private answer per study, independent of source lines and the outbox."""
        if (type(request) is not dict or set(request) != {'id', 'expected', 'text'}
                or type(request['id']) is not str or not study.ID.fullmatch(request['id'])
                or not study.valid_text(request['text'], 12000)):
            raise ValueError('invalid request')
        with self.lock:
            row = self.library.get('study', request['id'])
            if row is None or row.value is None:
                raise KeyError('study')
            if type(request['expected']) is not type(row.revision) or request['expected'] != row.revision:
                raise RevisionConflict('study revision conflict')
            value = dict(row.value)
            if request['text'].strip():
                value['attempt'] = request['text']  # leading spaces can be Markdown syntax
            else:
                value.pop('attempt', None)
            saved = self.library.save('study', row.entity_id, value, row.revision)
            return {'id': saved.entity_id, 'value': saved.value, 'revision': saved.revision}

    def study_reconnect(self, request):
        """Explicit full-study read. A local file never crosses the browser boundary."""
        if (type(request) is not dict or set(request) != {'id', 'expected', 'sha', 'mode'}
                or type(request['id']) is not str or not study.ID.fullmatch(request['id'])
                or type(request['expected']) is not str
                or type(request['sha']) is not str or not study.SHA.fullmatch(request['sha'])
                or request['mode'] not in ('file', 'cache')):
            raise ValueError('invalid request')

        def current():
            with self.lock:
                row = self.library.get('study', request['id'])
                if row is None or row.value is None:
                    raise KeyError('study')
                if row.revision != request['expected'] or row.value['sha'] != request['sha']:
                    raise RevisionConflict('study revision conflict')
                return row

        row = current()
        value = row.value
        text = None
        if request['mode'] == 'cache':
            # No published_open fallback here. A missing listing or a damaged
            # entry must never cause a GitHub read, a repair or a new study.
            repo = self.config()[0]['repo']
            listing = self._last_listing(repo) if repo and repo.lower() == value['repo'].lower() else None
            item = listing['files'].get(value['path']) if listing else None
            if (not item or item.get('format') != 'markdown' or item['sha'] != value['sha']
                    or self.community is None):
                raise Problem(422, 'no matching local source')
            data = self.community.listed_source(item['sha'], item['size'])
            if data is None:
                raise Problem(422, 'no matching local source')
            text = package.markdown_text(data)
        manifest = self.library.get('study_figures', row.entity_id)
        pins = manifest.value['items'] if manifest and manifest.value else {}
        if 'figure_set' in value and study.figure_set(pins) != value['figure_set']:
            pins = {}  # never use an incomplete or replaced set after restore
        row = current()  # another editor may have saved during disk I/O
        return {'name': value['title'], 'repo': value['repo'], 'path': value['path'], 'sha': value['sha'],
                'figurePins': pins, 'figureBase': study.key(value['repo'], value['path'], value['sha']),
                'text': text, 'figures': {}, 'study': {'id': row.entity_id, 'revision': row.revision, 'value': row.value}}

    def study_statement(self, request, data=None, bookmark=None):
        """Reconnect only a PDF with a live bookmark for this exact study revision."""
        if (type(request) is not dict or set(request) != {'id', 'expected'}
                or type(request['id']) is not str or not study.ID.fullmatch(request['id'])
                or type(request['expected']) is not str):
            raise ValueError('invalid study reference')
        ident = request['id']

        def check_study():
            row = self.library.get('study', ident)
            if row is None or row.value is None:
                raise KeyError('study')
            if row.revision != request['expected']:
                raise RevisionConflict('study revision conflict')

        def live(digest):
            row = self.library.get('study_page', study.bookmark_key(ident, digest))
            return row if row and row.value is not None else None

        supplied = data is not None
        if supplied:
            if (type(data) is not bytes or not 0 < len(data) <= published.MAX_PDF
                    or not re.match(br'%PDF-[12]\.[0-9]', data) or type(bookmark) is not str):
                raise ValueError('invalid statement')
            digest = hashlib.sha256(data).hexdigest()
        else:
            candidates = self.community.pdf_candidates(published.MAX_PDF) if self.community else []
            with self.lock:
                check_study()
                matches = [(sha, row.revision) for sha in candidates if (row := live(sha))]
            if len(matches) != 1:
                raise Problem(422, 'choose the original file')
            digest, bookmark = matches[0]
            try:
                cached = self.community.pdf(digest)
                if len(cached) > published.MAX_PDF:
                    raise Problem(422, 'choose the original file')
            except (KeyError, ValueError):
                raise Problem(422, 'choose the original file') from None
        with self.lock:
            check_study()
            row = live(digest)
            if not row or row.revision != bookmark:
                raise RevisionConflict('bookmark changed')
            result = {'file': digest, 'name': 'statement.pdf',
                      'mark': {'revision': row.revision, 'value': row.value}}
            if supplied:
                # A crashed browser can miss close. Bound retention even with lost replies.
                with self._statement_lock:
                    if len(self._statements) >= 4:
                        del self._statements[next(iter(self._statements))]
                    lease = secrets.token_hex(16)
                    self._statements[lease] = (digest, data)
                    result['lease'] = lease
            return result

    def statement_bytes(self, digest):
        # Bytes are immutable. Releasing another dialog's copy must not affect this one.
        with self._statement_lock:
            return next((raw for sha, raw in self._statements.values() if sha == digest), None)

    def study_release(self, request):
        if (type(request) is not dict or set(request) != {'lease'} or type(request['lease']) is not str
                or not re.fullmatch(r'[0-9a-f]{32}', request['lease'])):
            raise ValueError('invalid lease')
        with self._statement_lock:
            self._statements.pop(request['lease'], None)
        return {}

    def study_recent(self, request):
        if type(request) is not dict or set(request) != {'before'}:
            raise ValueError('invalid request')
        with self.lock:
            return self.library.recent_studies(request['before'])

    def study_drafts(self, request):
        """Local metadata only, independent of the current repository and board."""
        if type(request) is not dict or set(request) != {'before'}:
            raise ValueError('invalid request')
        with self.lock:
            return study.drafts(self.library, request['before'])

    def study_draft(self, request):
        """Reveal only the selected current answer. Never retrieve a superseded revision."""
        if (type(request) is not dict or set(request) != {'id', 'expected'}
                or type(request['id']) is not str or not study.ID.fullmatch(request['id'])
                or type(request['expected']) is not str):
            raise ValueError('invalid request')
        with self.lock:
            row = self.library.get('study', request['id'])
            if row is None or not row.value or 'attempt' not in row.value:
                raise KeyError('draft')
            if row.revision != request['expected']:
                raise RevisionConflict('study revision conflict')
            return {'text': row.value['attempt']}

    def study_notes(self, request):
        """The Documents reader never receives attempts or historical drafts."""
        if (type(request) is not dict or set(request) not in ({'id'}, {'id', 'expected'})
                or type(request['id']) is not str or not study.ID.fullmatch(request['id'])
                or ('expected' in request and type(request['expected']) is not str)):
            raise ValueError('invalid request')
        with self.lock:
            row = self.library.get('study', request['id'])
            if row is None or row.value is None:
                raise KeyError('study')
            if 'expected' in request and row.revision != request['expected']:
                raise RevisionConflict('study revision conflict')
            return {'id': row.entity_id, 'revision': row.revision, 'notes': row.value['notes']}

    def study_search(self, request):
        if type(request) is not dict or set(request) != {'query', 'before'}:
            raise ValueError('invalid request')
        with self.lock:
            return study.search(self.library, request['query'], request['before'])

    def study_document(self, request):
        if (type(request) is not dict or set(request) != {'id', 'expected', 'lang'}
                or type(request['id']) is not str or not study.ID.fullmatch(request['id'])
                or request['lang'] not in ('el', 'en')):
            raise ValueError('invalid request')
        with self.lock:
            row = self.library.get('study', request['id'])
            if row is None or row.value is None:
                raise KeyError('study')
            if type(request['expected']) is not type(row.revision) or row.revision != request['expected']:
                raise RevisionConflict('study revision conflict')
            if not row.value['notes']:
                raise ValueError('no saved notes')
            title, text = study.document_text(row.value, request['lang'])
            return self.documents.create_from_text({'title': title, 'course_id': None, 'course_title': '',
                'year': '', 'period': '', 'exam_label': '', 'problem': '', 'lang': request['lang']},
                'study-notes.md', text.encode('utf-8'))

    def study_note(self, request):
        progress = type(request) is dict and 'done' in request
        field = 'done' if progress else 'text'
        if (type(request) is not dict or set(request) != {'id', 'expected', 'line', field}
                or type(request['id']) is not str or not study.ID.fullmatch(request['id'])
                or type(request['line']) is not int
                or (type(request['done']) is not bool if progress else not study.valid_text(request['text'], 4000))):
            raise ValueError('invalid request')
        with self.lock:
            row = self.library.get('study', request['id'])
            if row is None or row.value is None:
                raise KeyError('study')
            if type(request['expected']) is not type(row.revision) or row.revision != request['expected']:
                raise RevisionConflict('study revision conflict')
            if not 1 <= request['line'] <= row.value['lines']:
                raise ValueError('invalid request')
            if progress:
                done = set(row.value.get('done', []))
                (done.add if request['done'] else done.discard)(request['line'])
                saved = self.library.save('study', row.entity_id, {**row.value, 'done': sorted(done)}, row.revision)
                return {'id': saved.entity_id, 'value': saved.value, 'revision': saved.revision}
            notes = [n for n in row.value['notes'] if n['line'] != request['line']]
            if request['text'].strip():
                notes.append({'line': request['line'], 'text': request['text'].strip(), 'updated': int(time.time())})
            saved = self.library.save('study', row.entity_id, {**row.value, 'notes': notes}, row.revision)
            return {'id': saved.entity_id, 'value': saved.value, 'revision': saved.revision}

    def published_open(self, request, *, study_source=False):
        """Open a file from the last listing of the default branch."""
        self._open_request(request, {'path', 'sha'} if study_source else {'path'})
        if study_source and 'figure' in request:
            raise ValueError('invalid study source')
        repo = self._repo()
        last = self._last_listing(repo)
        if not last or request['path'] not in last['files']:
            self.published()
            with self.lock:
                last = self._published
        item = last['files'].get(request['path']) if last and last['repo'] == repo else None
        if item is None:
            raise Problem(404, 'that file is not in the repository any more')
        if study_source and item.get('format') != 'markdown':
            raise Problem(409, 'expected a Markdown solution')
        return self._open_file(repo, item, request, study_source=study_source,
                               complete=last.get('truncated') is False)

    # ------------------------------------------------------------ the board: the repository on the course pages (D407)
    def _board_path(self):
        return self.root / 'community' / BOARD_FILE

    def _last_listing(self, repo):
        """The last list of the repository's files that this DesMou read: the GitHub view's, else the board kept on this
        device (D407: a course page's «Στο GitHub» after a restart needs no new call)."""
        with self.lock:
            last = self._published
        if last and last['repo'] == repo:
            return last
        kept = self._board_load(repo)
        if kept is None:
            return None
        files = {s['path']: s for e in kept['exams'] for s in published.exam_files(e)}
        return {'repo': repo, 'branch': kept['branch'], 'exams': kept['exams'], 'files': files,
                'truncated': kept.get('truncated')}

    def _course_resolver(self):
        """A function of `<semester>/<course>` to the catalogue's course id, from the public snapshot DesMou already has
        (desmou.sync, the same one the course pages are drawn from), or None when there is none. Nothing is created or
        fetched by asking: a cache that does not exist stays so."""
        from desmou.sync import SyncService
        if not (self.root / 'cache' / 'public-v1.sqlite3').is_file():
            return None
        try:
            service = SyncService(self.root)
            sid, manifest = service.cache.head()
            if sid is None:
                return None
            with self.lock:
                cached = self._catalogue
            if cached and cached[0] == sid:
                catalogue = cached[1]
            else:
                catalogue = service.catalogue(manifest)[0]
                with self.lock:
                    self._catalogue = (sid, catalogue)
        except (OSError, ValueError, KeyError, StopIteration, UnicodeDecodeError, sqlite3.Error):
            return None
        return lambda key: catalogue.resolve('mplas', key)

    def _board_load(self, repo, *, disk=False):
        """The kept board of `repo` ({...} as saved) or None: from memory, else from the file (checked; anything odd is
        dropped, never trusted)."""
        with self.lock:
            kept = self._board
        if not disk and kept is not None and kept['repo'] == repo:
            return kept
        path = self._board_path()
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > BOARD_MAX_BYTES:
                return None
            value = json.loads(path.read_text(encoding='utf-8'))
            archived = (type(value) is dict and value.get('schema') == BOARD_SCHEMA
                        and type(value.get('repo')) is str and value['repo'] != repo)
            if archived:
                raw = self.copies.saved_board(repo, BOARD_MAX_BYTES)
                if not raw:
                    return None
                value = json.loads(raw.decode('utf-8'))
        except (OSError, ValueError, RecursionError, sqlite3.Error):
            return None
        kept = self._checked_board(repo, value)
        if kept is None:
            return None
        if archived:
            kept.update(published_only=True, pending=0, roles={},
                        pulls=[p for p in kept['pulls'] if p.get('merged') is True and p.get('open') is False])
        if not disk:
            with self.lock:
                self._board = kept
        return kept

    @staticmethod
    def _checked_board(repo, value):
        try:
            if (type(value) is not dict or value.get('schema') != BOARD_SCHEMA or value.get('repo') != repo or type(value.get('exams')) is not list
                    or type(value.get('pulls')) is not list or type(value.get('roles')) is not dict or type(value.get('read_at')) is not int
                    or type(value.get('branch')) is not str or type(value.get('tree')) is not str or type(value.get('pending')) is not int):
                return None
            saved = [s for e in value['exams'] if type(e) is dict for s in published.exam_files(e)]
            # Rebuild the listing from checked paths, including both representations and local figures.
            exams = published.parse([f for s in saved for f in [s, *published.figure_files(s)]])
            sources = {s['path']: s.get('sources') for s in saved if type(s.get('path')) is str}
            for e in exams:
                for s in e['solutions']:
                    for rep in published.representations(s):
                        n = sources.get(rep['path'])
                        rep['sources'] = n if type(n) is int and 0 <= n <= published.MAX_ENTRIES else 0
            pulls = [p for p in map(board.kept_entry, value['pulls']) if p is not None]
            roles = {k: model.validate_roles(v) for k, v in value['roles'].items() if model.SHA1.fullmatch(str(k))}
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
            return None
        return {**value, 'exams': exams, 'pulls': pulls, 'roles': roles}

    def _retain_displaced_board(self, incoming):
        # Keep board.json compatible. Before another repository takes its
        # place, preserve only published material from a selected repository.
        path = self._board_path()
        if not self.copies.path.is_file() or path.is_symlink() or not path.is_file() or path.stat().st_size > BOARD_MAX_BYTES:
            return
        try:
            value = json.loads(path.read_text(encoding='utf-8'))
        except (ValueError, RecursionError):
            return
        repo = value.get('repo') if type(value) is dict else None
        if type(repo) is not str or repo == incoming or not self.copies.index(repo):
            return
        old = self._checked_board(repo, value)
        if old is None:
            return
        retained = {k: old[k] for k in ('schema', 'repo', 'branch', 'tree', 'read_at', 'exams')}
        retained.update(truncated=old.get('truncated') is not False, roles={}, pending=0,
                        pulls=[p for p in old['pulls'] if p.get('merged') is True and p.get('open') is False])
        raw = json.dumps(retained, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        if len(raw) > BOARD_MAX_BYTES:
            raise ValueError('invalid retained board size')
        self.copies.retain_board(repo, raw)

    def _board_save(self, kept):
        data = json.dumps(kept, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        if len(data) > BOARD_MAX_BYTES:
            return  # kept in memory only (a repository this large is for DesMou's Worker, D402 G3)
        from desmou.library import directory
        folder = self._board_path().parent
        directory(folder)
        part = folder / ('.%s.%s.part' % (BOARD_FILE, secrets.token_hex(6)))
        fd = os.open(part, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0), 0o600)
        try:
            with os.fdopen(fd, 'wb') as out:
                out.write(data)
                out.flush()
                os.fsync(out.fileno())
            self._retain_displaced_board(kept['repo'])
            os.replace(part, self._board_path())
        except BaseException:
            part.unlink(missing_ok=True)
            raise

    def _selection(self, repo, path, version):
        # Both the active listing and the durable board must support the
        # exact selection. Another instance can refresh during a download.
        if self._repo() != repo:
            raise RevisionConflict('repository changed')
        for listing in (self._last_listing(repo), self._board_load(repo, disk=True)):
            if not listing or listing.get('truncated') is not False:
                raise RevisionConflict('refresh the complete board')
            match = next(((e, s) for e in listing['exams'] for s in e['solutions']
                          if s['path'] == path), None)
            if not match:
                raise RevisionConflict('solution missing')
            source, parts, info = offline.plan(*match)
            if info['version'] != version:
                raise RevisionConflict('solution changed')
            if not info['allowed']:
                raise Problem(413, 'unsupported selection')
        return source, parts

    def _copy_part(self, repo, item):
        data = self.copies.read(repo, item)
        if data is None and self.community:
            key, size = item['sha'], item['size']
            if item['path'].endswith('/main.md'):
                data = self.community.listed_source(key, size)
            elif item['path'].endswith('.pdf'):
                digest = self.community.listed_pdf(key, size, published.MAX_PDF)
                if digest:
                    data = self.community.pdf(digest)
            else:
                data = self.community.listed_figure(key, size)
        if data is None:
            if self._repo() != repo:
                raise RevisionConflict('repository changed')
            data = self._read_blob(repo, item, offline.limit(item), 'file too large')
        return offline.verify(item, data)

    def reading_copy(self, request):
        if (type(request) is not dict or set(request) != {'action', 'repo', 'path', 'version', 'expected'}
                or request['action'] not in ('save', 'check', 'remove')
                or any(type(request[k]) is not str for k in ('repo', 'path', 'version'))
                or (request['expected'] is not None and (type(request['expected']) is not str
                    or not re.fullmatch('[a-f0-9]{64}', request['expected'])))):
            raise ValueError('invalid selection')
        repo, path, action = request['repo'], request['path'], request['action']
        version, expected = request['version'], request['expected']
        if action == 'remove':
            # Deletion works even after the publication has left the board.
            with self.lock:
                if repo != self._repo() or not expected or version != expected:
                    raise RevisionConflict('selection changed')
                self.copies.replace(repo, path, expected)
            return {'saved': None}
        source, parts = self._selection(repo, path, version)
        try:
            if action == 'check':
                if expected != version:
                    raise RevisionConflict('different version')
                data = self.copies.check(repo, source, version, parts)
            else:
                if self.copies.index(repo).get(source) != expected:
                    raise RevisionConflict('copy changed')
                data = [self._copy_part(repo, p) for p in parts]
            with self.lock:
                self._selection(repo, path, version)
                if action == 'save':
                    self.copies.replace(repo, source, expected, version, parts, data)
        except RevisionConflict:
            raise
        except offline.Full:
            raise Problem(507, 'reading storage full')
        except ValueError as exc:
            raise Problem(422, 'invalid reading copy') from exc
        # Only the existing Markdown renderer knows which targets are
        # images. This public text is never mounted or saved as a study.
        text = next((package.markdown_text(body) for p, body in zip(parts, data)
                     if p['path'].endswith('/main.md')), '')
        return {'saved': version, 'text': text, 'count': len(parts)}

    def _board_answer(self, kept, fresh):
        course_of = self._course_resolver()
        items = board.build(kept['exams'], kept['pulls'], course_of)
        orphaned = self.copies.describe(kept['repo'], items, bool(kept.get('truncated')))
        return {'published_only': kept.get('published_only') is True,
                'orphaned': orphaned or {}, 'repo': kept['repo'], 'read_at': kept['read_at'], 'fresh': fresh, 'truncated': bool(kept.get('truncated')),
                'pending': kept['pending'], 'catalogue': course_of is not None, 'items': items, 'max_pdf': published.MAX_PDF,
                'me': self.credentials.public().get('login'), 'rate': self._rate()}

    def board_state(self, request):
        """USER 09/12/2026 (D406 (a)): what the solutions repository holds, for the course pages: published solutions with
        the stamp of the pull request that brought them or without one, submissions at their stage, and the reviews'
        comments. `{refresh: false}` answers from what was read last (no call to GitHub; `read_at` None when nothing was
        read yet); `{refresh: true}` reads GitHub again, only what changed. No sign-in is needed; with one, GitHub allows
        5,000 calls an hour instead of 60 per network address."""
        if type(request) is not dict or set(request) != {'refresh'} or type(request['refresh']) is not bool:
            raise ValueError('invalid request')
        repo = self._repo()
        if not request['refresh']:
            kept = self._board_load(repo)
            if kept is None:
                # A pre-0.74 switch could leave bytes without any listing.
                # Allow removal by exact version, never fabricate a reader row.
                orphaned = self.copies.describe(repo, [], False)
                return {'repo': repo, 'orphaned': orphaned or {}, 'read_at': None, 'fresh': False, 'truncated': False, 'pending': 0, 'catalogue': self._course_resolver() is not None,
                        'items': [], 'max_pdf': published.MAX_PDF, 'me': self.credentials.public().get('login'), 'rate': self._rate()}
            return self._board_answer(kept, False)
        asked = time.monotonic()
        with self._board_refresh:
            kept = self._board_load(repo)
            if kept is not None and self._board_done > asked:
                return self._board_answer(kept, True)  # asked while another refresh was reading: that one's result, no second reading
            listing = self.published()
            if listing['repo'] != repo or self._repo() != repo:
                raise RevisionConflict('repository changed')
            client = self.client(required=False)
            try:
                pulls = [p for p in client.pulls(repo, 'all') if p['head_ref'].startswith(sandbox.BRANCH_PREFIX)
                         and (p['state'] == 'open' or p['merged'])]
            except GitHubError as e:
                raise _problem(e)
            pulls.sort(key=lambda p: -p['number'])
            pulls = pulls[:board.MAX_PULLS]
            old = {p['number']: p for p in (kept or {}).get('pulls', [])}
            roles = dict((kept or {}).get('roles', {}))
            entries, pending, read = [], 0, 0
            for pr in pulls:
                previous = old.get(pr['number'])
                if board.same_pull(previous, pr):
                    entries.append(previous)
                    continue
                left = github.rate(client.token)
                if read >= BOARD_DETAILS or (left is not None and left['remaining'] < BOARD_RESERVE):
                    pending += 1
                    if previous is not None:
                        entries.append({**previous, 'outdated': True})  # what was read before, said to be older than GitHub's
                    continue
                try:
                    reviews = client.reviews(repo, pr['number'])
                    files = client.files(repo, pr['number'])
                    if pr['base_sha'] not in roles:
                        roles[pr['base_sha']] = client.roles(repo, pr['base_sha'])
                except GitHubError as e:
                    if e.status != 429:
                        raise _problem(e)
                    pending += 1  # GitHub's limit reached on the way: what is read so far is kept, the rest waits
                    if previous is not None:
                        entries.append({**previous, 'outdated': True})
                    continue
                except ValueError:
                    continue  # no valid roles file at that commit: no stage can be computed, the submission is left out
                read += 1
                entries.append(board.entry(repo, pr, reviews, files, roles[pr['base_sha']]))
            keep_roles = dict(list(roles.items())[-BOARD_ROLES:])
            kept = {'schema': BOARD_SCHEMA, 'repo': repo, 'branch': listing['branch'], 'tree': listing['tree'], 'truncated': listing['truncated'],
                    'read_at': int(time.time()), 'pending': pending,
                    'exams': listing['exams'], 'pulls': entries, 'roles': keep_roles}
            with self.lock:
                if repo != self._repo():
                    raise RevisionConflict('repository changed')
                self._board = kept
                self._board_done = time.monotonic()
                try:
                    self._board_save(kept)
                except (OSError, ValueError, sqlite3.Error):
                    pass  # not kept on this device this time; the answer is still right
            return self._board_answer(kept, True)

    def board_open(self, request):
        """Open a listed statement or solution of a submission, from the repository that holds its head."""
        self._open_request(request, {'number', 'path'})
        if type(request['number']) is not int:
            raise ValueError('invalid request')
        repo = self._repo()
        kept = self._board_load(repo)
        pr = next((p for p in (kept or {}).get('pulls', []) if p['number'] == request['number']), None)
        if pr is None:
            raise Problem(404, 'that file is not in the last list')
        pdfs = [{**f, 'sha': f['blob'], 'size': 0} for f in pr['pdfs']]
        item = next((f for f in pr.get('markdowns', []) + pdfs if f['path'] == request['path']), None)
        if item is None:
            raise Problem(404, 'that file is not in the last list')
        return self._open_file(self._blob_repo(pr, repo), item, request)

    def pull(self, request):
        number = request.get('number')
        if type(number) is not int or not 0 < number < 10 ** 9:
            raise ValueError('invalid number')
        return self._detail(self.client(required=False), self._repo(), number)

    def pull_open(self, request):
        """Read Markdown or a figure from the file list of the revision under review."""
        self._open_request(request, {'number', 'head', 'path', 'sha'})
        number, head = request['number'], request['head']
        if type(number) is not int or not 0 < number < 10 ** 9 or type(head) is not str or not model.SHA1.fullmatch(head):
            raise ValueError('invalid request')
        repo, client = self._repo(), self.client(required=False)
        changed = 'the submission changed while you were reading it; look at the new version'
        if self._gh(client.pull, repo, number)['head'] != head:
            raise Problem(409, changed)
        files = self._gh(client.files, repo, number)
        pr = self._gh(client.pull, repo, number)
        if pr['head'] != head:
            raise Problem(409, changed)
        item = next((f for f in board.pull_markdowns(files, board.pull_folder(files)) if f['path'] == request['path']), None)
        if item is None:
            raise Problem(404, 'that file is not in the last list')
        return self._open_file(self._blob_repo(pr, repo), item, request)

    def review(self, request):
        if type(request) is not dict or set(request) != {'number', 'event', 'body', 'head'}:
            raise ValueError('invalid request')
        number, event, body, head = request['number'], request['event'], request['body'], request['head']
        if type(body) is not str or len(body) > 20000 or event not in ('APPROVE', 'REQUEST_CHANGES', 'COMMENT'):
            raise ValueError('invalid review')
        if event != 'APPROVE' and not body.strip():
            raise Problem(400, 'write what should change')
        repo, client = self._repo(), self.client()
        detail = self._detail(client, repo, number)
        pr, me = detail['pull'], detail['me']
        if pr['head'] != head:
            raise Problem(409, 'the submission changed while you were reading it; look at the new version')
        if pr['state'] != 'open':
            raise Problem(409, 'the pull request is not open')
        if me and me.lower() == pr['author'].lower() and event != 'COMMENT':
            raise Problem(403, 'the solver cannot review their own submission')
        if event == 'APPROVE' and 'coordinators' in detail['my_roles']:
            # The coordinator's approval carries the key when it completes the approvals (USER D135).
            mock = detail['reviews'] + [{'id': 0, 'user': me, 'state': 'APPROVED', 'commit_id': head}]
            would = model.evaluate(pr, mock, detail['roles'])
            if would['ready'] and would['coordinator'] and would['coordinator'].lower() == me.lower():
                k = keys.compute(repo, number, head, keys.content_hash(detail['files']), me)
                body = (body.rstrip() + '\n\n' if body.strip() else '') + 'Κλειδί επιβεβαίωσης / confirmation key:\n' + keys.line(k, repo, number, head)
        self._gh(client.review, repo, number, event, body, head)
        return self._detail(client, repo, number)

    def merge(self, request):
        if type(request) is not dict or set(request) != {'number', 'head'}:
            raise ValueError('invalid request')
        repo, client = self._repo(), self.client()
        detail = self._detail(client, repo, request['number'])
        if 'coordinators' not in detail['my_roles']:
            raise Problem(403, 'only a coordinator publishes')
        if not detail['evaluation']['ready']:
            raise Problem(409, 'not ready for publication yet')
        if detail['pull']['head'] != request['head']:
            raise Problem(409, 'the submission changed; look at it again')
        self._gh(client.merge, repo, request['number'], request['head'])
        return self._detail(client, repo, request['number'])

    def key(self, request):
        detail = self.pull(request)
        if not detail['key']:
            e = detail['evaluation']
            raise Problem(409, 'not approved yet', {'missing': e['missing'], 'blocking': e['blocking'], 'stale': e['stale']})
        return detail

    def verify(self, request):
        text = request.get('text')
        if type(text) is not str or len(text) > 2000:
            raise ValueError('invalid text')
        try:
            return keys.verify(text, self.client(required=False))
        except GitHubError as e:
            raise Problem(502, e.reason)
        except ValueError as e:
            raise Problem(409, str(e))

    def forum_post(self, request):
        """Prepare local Forum text and a checked copy of the approved solution."""
        repo, number = self._repo(), request.get('number')
        client = self.client(required=False)
        detail = self.key({'number': number})
        pr, files = detail['pull'], detail['files']
        pdfs = [f for f in files if f['blob'] and f['path'].endswith('.pdf') and '/' in f['path'] and f['path'].rsplit('/', 1)[1].startswith('lysi')]
        markdowns = board.pull_markdowns(files, board.pull_folder(files)) if not pdfs else []
        if len(pdfs) == 1:
            attachment = {**pdfs[0], 'sha': pdfs[0]['blob'], 'size': 0}
            source = attachment['path'][:-4]
            markdown = False
        elif len(markdowns) == 1:
            attachment = markdowns[0]
            source = attachment['path'].rsplit('/', 1)[0]
            markdown = True
        else:
            raise Problem(409, 'the submission must have exactly one solution')
        manifest_paths = {source + '/' + name for name in ('desmou.json', legacy.PREV_SOLUTION_MANIFEST, legacy.SOLUTION_MANIFEST)}
        manifest = [f for f in files if f['blob'] and f['path'] in manifest_paths]
        meta = {}
        if manifest:
            try:
                meta = json.loads(self._gh(client.blob_bytes, self._blob_repo(pr, repo), manifest[0]['blob'], 65536).decode('utf-8'))
            except (ValueError, UnicodeDecodeError):
                meta = {}
        data = self._read_blob(self._blob_repo(pr, repo), attachment, package.MAX_MARKDOWN if markdown else published.MAX_PDF,
                               'the solution is too large: open it on GitHub')
        if markdown:
            package.markdown_text(data)
        e = detail['evaluation']
        path = attachment['path']
        info = {'key': detail['key']['key'], 'repo': repo, 'number': number, 'head': pr['head'], 'merge_commit': pr['merge_commit'],
                'url': pr['url'] or '', 'author': pr['author'], 'reviewers': e['reviewers'], 'coordinator': e['coordinator'],
                'title': meta.get('title') or pr['title'], 'course': (path.split('/')[1].replace('_', ' ') if path.count('/') >= 2 else ''),
                'year': meta.get('year') or '', 'period': meta.get('period') or '', 'problem': meta.get('problem'),
                'license': meta.get('license') or '?', 'pdf_path': None if markdown else path,
                'markdown_path': path if markdown else None, 'source_path': source}
        post = forum.post(info)
        folder = self.root / 'private' / 'forum-posts' / ('%s-%s-%d' % (repo.split('/')[0], repo.split('/')[1], number))
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        attachment_name = attachment.get('name') or path.rsplit('/', 1)[1]
        for name, content in (('post.txt', post['text'].encode('utf-8')), ('post-bbcode.txt', post['bbcode'].encode('utf-8')),
                              (attachment_name, data)):
            target = folder / name
            if target.is_symlink():
                raise ValueError('unsafe folder')
            target.write_bytes(content)
        if request.get('reveal') and self.revealer:
            self.revealer(folder)
        return {**post, 'folder': str(folder), 'attachment_name': attachment_name, 'pdf_name': None if markdown else attachment_name}

    @staticmethod
    def _blob_repo(pr, repo):
        """Where the files of a pull request can be read: a head in a fork, until it is merged, lives only there."""
        head = pr.get('head_repo')
        return head if head and not pr['merged'] and head.lower() != repo.lower() else repo

    def qr(self, request):
        """The QR code of a pull request's page, to open it on a phone (GitHub Mobile or the
        browser): the address is built here from the configured repository, never sent by the page."""
        number = request.get('number')
        if type(number) is not int or not 0 < number < 10 ** 9:
            raise ValueError('invalid number')
        url = '%s/%s/pull/%d' % (github.bases()[1], self._repo(), number)
        return {'url': url, 'rows': qr.rows(url)}

    def kit(self, request):
        """The sandbox files for the owner, written to `<data root>/sandbox-kit/` and opened."""
        if (type(request) is not dict or set(request) - {'maintainer', 'coordinators', 'reviewers',
                                                         'solvers', 'reveal', 'check'}
                or type(request.get('check', False)) is not bool
                or any(type(request.get(name, [])) is not list for name in ('coordinators', 'reviewers', 'solvers'))):
            raise ValueError('invalid request')
        repo = self.config()[0]['repo'] or 'OWNER/desmou-solutions-sandbox'
        if not model.valid_login(request.get('maintainer')):
            raise Problem(400, 'invalid maintainer')
        try:
            # The maintainer is a person (a code owner): never the repository's owner by default, which may be an organization.
            args = (request.get('coordinators', []), request.get('reviewers', []), request.get('solvers', []))
            roles = sandbox.roles_file(*args, maintainers=[request['maintainer']])
            panel = sandbox.panel_capacity(roles)
            if request.get('check'):
                return {'panel': panel}
            files = sandbox.kit(repo, request['maintainer'], *args)
        except ValueError as e:
            raise Problem(400, str(e))
        folder = self.root / 'sandbox-kit'
        for rel, text in files.items():
            target = folder.joinpath(*rel.split('/'))
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.is_symlink():
                raise ValueError('unsafe folder')
            target.write_text(text, encoding='utf-8')
        if request.get('reveal') and self.revealer:
            self.revealer(folder)
        return {'folder': str(folder), 'files': sorted(files), 'panel': panel}


def _body(handler):
    length = handler.one('Content-Length')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > len(str(LIMIT)) or int(length) > LIMIT or handler.one('Content-Type') != 'application/json'):
        raise ValueError('invalid body')
    raw = handler.rfile.read(int(length))
    if len(raw) != int(length):
        raise ValueError('short body')
    data = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
    if type(data) is not dict:
        raise ValueError('invalid body')
    return data


def _upload(handler, api):
    length, doc = handler.one('Content-Length'), handler.one('X-DesMou-Doc')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > 9 or int(length) > package.MAX_FILE or handler.one('Content-Type') != 'application/pdf' or not doc):
        raise ValueError('invalid upload')
    data = handler.rfile.read(int(length))
    if len(data) != int(length):
        raise ValueError('short body')
    return api.upload_pdf(doc, data)


def _statement_file(handler, api):
    length = handler.one('Content-Length')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > 9 or not 1 <= int(length) <= published.MAX_PDF
            or handler.one('Content-Type') != 'application/pdf'):
        raise ValueError('invalid statement')
    request = {'id': handler.one('X-DesMou-Study'), 'expected': handler.one('X-DesMou-Revision')}
    bookmark = handler.one('X-DesMou-Bookmark')
    raw = handler.rfile.read(int(length))
    if len(raw) != int(length):
        raise ValueError('short body')
    return api.study_statement(request, raw, bookmark)


def _problem(e):
    """The page's answer to a refused or failed GitHub call (D404: GitHub's rate limit is a 429 of its own)."""
    status = (502 if e.status == 0 else 404 if e.status == 404 else 429 if e.status == 429 else 403 if e.status in (401, 403)
              else 409 if e.status in (409, 422) else 502)
    return Problem(status, e.reason)


def handle(handler, method):
    """Serve one workflow route; True if the path was one of them."""
    s, path = handler.server, handler.path
    if method != 'POST' or (path not in POSTS and path not in (PDF_ROUTE, STATEMENT_ROUTE)):
        return False
    if not s.workflow_slot.acquire(timeout=2):
        handler.deny(429)
        return True
    api = s.workflow
    try:
        if path == STATEMENT_ROUTE:
            return handler.reply(200, _statement_file(handler, api)) or True
        if path == PDF_ROUTE:
            return handler.reply(200, _upload(handler, api)) or True
        data = _body(handler)
        # A sample must never issue a plausible device code or accept credentials.
        if api.demo and path.startswith('/api/github/') and path != '/api/github/status':
            raise Problem(403, 'GitHub sign-in is unavailable in the demo')
        routes = {
            '/api/workflow/focus': lambda: api.focus_routes.handle(data),
            '/api/github/status': lambda: api.status(),
            '/api/github/config': lambda: api.set_config(data),
            '/api/github/login/start': lambda: api.login_start(),
            '/api/github/login/state': lambda: api.login_state(),
            '/api/github/login/cancel': lambda: api.login_cancel(),
            '/api/github/token': lambda: api.set_token(data.get('token')),
            '/api/github/logout': lambda: api.logout(),
            '/api/github/open': lambda: api.open(data),
            '/api/workflow/preview': lambda: api.preview(data),
            '/api/workflow/pdf/remove': lambda: api.remove_pdf(data),
            '/api/workflow/prepare': lambda: api.prepare(data),
            '/api/workflow/outbox': lambda: api.outbox(),
            '/api/workflow/send': lambda: api.send(data),
            '/api/workflow/discard': lambda: api.discard(data),
            '/api/workflow/route': lambda: api.route(),
            '/api/workflow/pulls': lambda: api.pulls(),
            '/api/workflow/pull': lambda: api.pull(data),
            '/api/workflow/pull/open': lambda: api.pull_open(data),
            '/api/workflow/published': lambda: api.published(),
            '/api/workflow/published/open': lambda: api.published_open(data),
            '/api/workflow/review': lambda: api.review(data),
            '/api/workflow/merge': lambda: api.merge(data),
            '/api/workflow/key': lambda: api.key(data),
            '/api/workflow/verify': lambda: api.verify(data),
            '/api/workflow/forum': lambda: api.forum_post(data),
            '/api/workflow/kit': lambda: api.kit(data),
            '/api/workflow/qr': lambda: api.qr(data),
            '/api/workflow/board': lambda: api.board_state(data),
            '/api/workflow/board/open': lambda: api.board_open(data),
            '/api/workflow/offline': lambda: api.reading_copy(data),
            '/api/workflow/study/open': lambda: api.published_open(data, study_source=True),
            '/api/workflow/study/variant': lambda: api.study_variant(data),
            '/api/workflow/study/matches': lambda: api.study_matches(data),
            '/api/workflow/study/page': lambda: api.study_page(data),
            '/api/workflow/study/statement': lambda: api.study_statement(data),
            '/api/workflow/study/release': lambda: api.study_release(data),
            '/api/workflow/study/recent': lambda: api.study_recent(data),
            '/api/workflow/study/reconnect': lambda: api.study_reconnect(data),
            '/api/workflow/study/drafts': lambda: api.study_drafts(data),
            '/api/workflow/study/history': lambda: api.study_history(data),
            '/api/workflow/study/draft': lambda: api.study_draft(data),
            '/api/workflow/study/notes': lambda: api.study_notes(data),
            '/api/workflow/study/read': lambda: api.study_read(data),
            '/api/workflow/study/edit': lambda: api.study_edit(data),
            '/api/workflow/study/attempt': lambda: api.study_attempt(data),
            '/api/workflow/study/note': lambda: api.study_note(data),
            '/api/workflow/study/search': lambda: api.study_search(data),
            '/api/workflow/study/document': lambda: api.study_document(data),
        }
        result = routes[path]()
        if type(result) is tuple:
            mime, raw = result
            return handler.reply(200, raw, mime=mime) or True
        return handler.reply(200, result) or True
    except Problem as e:
        handler.reply(e.status, {'error': e.reason, 'details': e.details})
    except GitHubError as e:  # any call not wrapped by _gh: a reason, never a dropped connection
        handler.reply(502, {'error': str(e.reason)[:200], 'details': None})
    except RevisionConflict:
        handler.deny(409)
    except KeyError:
        handler.deny(404)
    except (ValueError, TypeError, RecursionError):
        handler.deny(400)
    except (OSError, sqlite3.Error):
        handler.deny(503)
    finally:
        s.workflow_slot.release()
    return True
