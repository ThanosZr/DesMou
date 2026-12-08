"""Sign-in to GitHub without git (USER D135): a GitHub App's device code, or a fine-grained token.

Device code (main way, GitHub "Generating a user access token for a GitHub App"): DesMou asks
github.com for a code with the App's **client ID only** (no client secret exists in DesMou), the
person enters the code at https://github.com/login/device in any browser or phone, DesMou polls
at the interval GitHub gives (``slow_down`` adds 5 s) and receives a user access token (8 hours)
and a refresh token (about 6 months); the refresh needs no client secret for a device-code token.
The token can do only what both the person and the App may do, in the repositories where the
owner installed the App.

Fine-grained token (alternative): the person creates it on github.com from a pre-filled link
(name, owner, expiry, contents and pull requests write) and pastes it into DesMou. GitHub does not
let a fine-grained token contribute where its owner is only an outside or repository collaborator,
so this works in an organization's repository (members) or for the repository's owner.

Either token is kept by the operating system's credential store (Windows Credential Manager,
macOS Keychain, the Secret Service on Linux through ``secret-tool``); if none is available it is
kept in memory until DesMou stops, never in a file. The page never receives it.
"""
import base64
import ctypes
import json
import shutil
import subprocess
import sys
import threading
import time
from urllib.parse import urlencode

from desmou import legacy
from desmou.workflow.github import GitHubError, Http, bases

SERVICE = 'DesMou'  # macOS Keychain
SECRET_SERVICE = 'desmou'  # Linux Secret Service
TARGET = 'DesMou/github'  # Windows Credential Manager
ACCOUNT = 'github'
GRANT = 'urn:ietf:params:oauth:grant-type:device_code'
CLIENT_ID = __import__('re').compile(r'(?:Iv[0-9]\.[0-9a-f]{16}|Iv[0-9]{2}[A-Za-z0-9]{12,40}|[A-Za-z0-9]{20})')
TOKEN = __import__('re').compile(r'(?:ghu|gho|github_pat)_[A-Za-z0-9_]{20,250}')


def valid_client_id(value):
    return type(value) is str and CLIENT_ID.fullmatch(value) is not None


def valid_token(value):
    return type(value) is str and TOKEN.fullmatch(value) is not None


def token_link(owner, name='DesMou', days=90):
    """The pre-filled github.com page for a fine-grained token (contents and pull requests
    write, metadata read implied); the person still picks the repository there."""
    query = urlencode({'name': name, 'description': 'DesMou: submit and review solutions', 'target_name': owner,
                       'expires_in': days, 'contents': 'write', 'pull_requests': 'write'})
    return bases()[1] + '/settings/personal-access-tokens/new?' + query


# ------------------------------------------------------------------ device code
def device_start(client_id, http=None):
    """{device_code, user_code, verification_uri, expires_in, interval}."""
    if not valid_client_id(client_id):
        raise GitHubError(0, 'invalid client ID')
    status, value = (http or Http()).request('POST', bases()[1] + '/login/device/code', body={'client_id': client_id},
                                             accept='application/json', form=True)
    if status != 200 or type(value) is not dict or 'device_code' not in value:
        raise GitHubError(status, (value or {}).get('error', 'device code refused') if type(value) is dict else 'device code refused')
    uri = value.get('verification_uri')
    if uri != bases()[1] + '/login/device':
        raise GitHubError(0, 'unexpected verification address')
    return {'device_code': value['device_code'], 'user_code': value['user_code'], 'verification_uri': uri,
            'expires_in': int(value.get('expires_in', 900)), 'interval': int(value.get('interval', 5))}


def _token_reply(value):
    now = int(time.time())
    access = value.get('access_token')
    if not valid_token(access):
        raise GitHubError(0, 'unexpected token')
    refresh = value.get('refresh_token')
    return {'access': access, 'refresh': refresh if type(refresh) is str and refresh.startswith('ghr_') else None,
            'expires_at': now + int(value['expires_in']) if value.get('expires_in') else None,
            'refresh_expires_at': now + int(value['refresh_token_expires_in']) if value.get('refresh_token_expires_in') else None}


def device_poll(client_id, device_code, http=None):
    """One poll: ('ok', token) | ('pending', None) | ('slow_down', interval) | ('expired'|'denied'|'error', reason)."""
    status, value = (http or Http()).request('POST', bases()[1] + '/login/oauth/access_token', accept='application/json', form=True,
                                             body={'client_id': client_id, 'device_code': device_code, 'grant_type': GRANT})
    if type(value) is not dict:
        return 'error', 'no answer'
    if 'access_token' in value:
        return 'ok', _token_reply(value)
    error = value.get('error')
    if error == 'authorization_pending':
        return 'pending', None
    if error == 'slow_down':
        return 'slow_down', int(value.get('interval', 10))
    if error == 'expired_token':
        return 'expired', 'the code expired; start again'
    if error == 'access_denied':
        return 'denied', 'cancelled on GitHub'
    return 'error', {'device_flow_disabled': 'the App has no device flow (owner: enable it)',
                     'incorrect_client_credentials': 'wrong client ID', 'incorrect_device_code': 'start again'}.get(error, 'refused')


def refresh(client_id, refresh_token, http=None):
    status, value = (http or Http()).request('POST', bases()[1] + '/login/oauth/access_token', accept='application/json', form=True,
                                             body={'client_id': client_id, 'grant_type': 'refresh_token', 'refresh_token': refresh_token})
    if type(value) is not dict or 'access_token' not in value:
        raise GitHubError(status, 'refresh refused; sign in again')
    return _token_reply(value)


class DeviceLogin:
    """One device-code sign-in in a background thread (cancellable); `state()` for the page."""

    def __init__(self, client_id, on_token, http=None, poll_interval=None):
        # poll_interval: tests against the fake GitHub only; otherwise GitHub's own interval.
        self.client_id, self.on_token, self.http, self.poll_interval = client_id, on_token, http, poll_interval
        self.cancelled = threading.Event()
        self.info = device_start(client_id, http)
        self.status, self.reason = 'waiting', None
        self.deadline = time.time() + self.info['expires_in']
        self.thread = threading.Thread(target=self._run, name='desmou-device-login', daemon=True)
        self.thread.start()

    def _run(self):
        interval = self.poll_interval if self.poll_interval is not None else max(5, self.info['interval'])
        while not self.cancelled.is_set():
            if time.time() > self.deadline:
                self.status, self.reason = 'expired', 'the code expired; start again'
                return
            if self.cancelled.wait(interval):
                break
            try:
                kind, value = device_poll(self.client_id, self.info['device_code'], self.http)
            except GitHubError as e:
                kind, value = 'error', e.reason
            if kind == 'pending':
                continue
            if kind == 'slow_down':
                interval = max(interval + 5, value)  # GitHub: add 5 s (or the interval it names)
                continue
            if kind == 'ok':
                try:
                    self.on_token(value)
                    self.status = 'done'
                except Exception as e:  # stored or not, the page must learn the outcome
                    self.status, self.reason = 'error', str(e)[:200]
                return
            self.status, self.reason = kind, value
            return
        self.status = 'cancelled'

    def cancel(self):
        self.cancelled.set()

    def state(self):
        return {'status': self.status, 'reason': self.reason, 'user_code': self.info['user_code'],
                'verification_uri': self.info['verification_uri'], 'expires_at': int(self.deadline)}


# ------------------------------------------------------------------ token store
class MemoryStore:
    name = 'memory'

    def __init__(self):
        self.value = None

    def save(self, text):
        self.value = text

    def load(self):
        return self.value

    def delete(self):
        self.value = None


class WindowsStore:
    """Windows Credential Manager (CredWriteW / CredReadW / CredDeleteW), a generic credential."""
    name = 'windows'

    def __init__(self, target=TARGET):
        from ctypes import wintypes
        self.TARGET = target  # tests use their own target, never the person's credential

        class CREDENTIAL(ctypes.Structure):
            _fields_ = [('Flags', wintypes.DWORD), ('Type', wintypes.DWORD), ('TargetName', wintypes.LPWSTR),
                        ('Comment', wintypes.LPWSTR), ('LastWritten', wintypes.FILETIME), ('CredentialBlobSize', wintypes.DWORD),
                        ('CredentialBlob', ctypes.POINTER(ctypes.c_ubyte)), ('Persist', wintypes.DWORD),
                        ('AttributeCount', wintypes.DWORD), ('Attributes', ctypes.c_void_p), ('TargetAlias', wintypes.LPWSTR),
                        ('UserName', wintypes.LPWSTR)]
        self.CREDENTIAL = CREDENTIAL
        self.api = ctypes.WinDLL('advapi32', use_last_error=True)
        self.api.CredWriteW.argtypes = [ctypes.POINTER(CREDENTIAL), wintypes.DWORD]
        self.api.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.POINTER(CREDENTIAL))]
        self.api.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
        self.api.CredFree.argtypes = [ctypes.c_void_p]

    def save(self, text):
        blob = text.encode('utf-8')
        if len(blob) > 2560:
            raise ValueError('credential too large')
        buf = (ctypes.c_ubyte * len(blob)).from_buffer_copy(blob)
        cred = self.CREDENTIAL(Flags=0, Type=1, TargetName=self.TARGET, Comment=None, CredentialBlobSize=len(blob),
                               CredentialBlob=ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte)), Persist=2, AttributeCount=0,
                               Attributes=None, TargetAlias=None, UserName=ACCOUNT)
        if not self.api.CredWriteW(ctypes.byref(cred), 0):
            raise OSError(ctypes.get_last_error(), 'CredWriteW failed')

    def load(self):
        ptr = ctypes.POINTER(self.CREDENTIAL)()
        if not self.api.CredReadW(self.TARGET, 1, 0, ctypes.byref(ptr)):
            return None
        try:
            c = ptr.contents
            return bytes(c.CredentialBlob[:c.CredentialBlobSize]).decode('utf-8')
        finally:
            self.api.CredFree(ptr)

    def delete(self):
        self.api.CredDeleteW(self.TARGET, 1, 0)


class CommandStore:
    """macOS ``security`` or Linux ``secret-tool``; the secret goes through stdin, never argv."""

    def __init__(self, kind, exe, account=ACCOUNT, service=None):
        self.name, self.exe, self.account = kind, exe, account
        self.service = service or (SECRET_SERVICE if kind == 'secret-tool' else SERVICE)

    def _run(self, args, data=None):
        return subprocess.run([self.exe] + args, input=data, capture_output=True, timeout=15)

    def save(self, text):
        encoded = base64.b64encode(text.encode('utf-8')).decode('ascii')  # no quoting issues
        if self.name == 'secret-tool':
            r = self._run(['store', '--label=DesMou GitHub', 'service', self.service, 'account', self.account], encoded.encode('ascii'))
        else:
            r = self._run(['-i'], ('add-generic-password -U -s %s -a %s -w %s\n' % (self.service, self.account, encoded)).encode('ascii'))
        if r.returncode != 0:
            raise OSError('credential store refused')

    def load(self):
        if self.name == 'secret-tool':
            r = self._run(['lookup', 'service', self.service, 'account', self.account])
        else:
            r = self._run(['find-generic-password', '-s', self.service, '-a', self.account, '-w'])
        if r.returncode != 0 or not r.stdout.strip():
            return None
        try:
            return base64.b64decode(r.stdout.strip(), validate=True).decode('utf-8')
        except ValueError:
            return None

    def delete(self):
        if self.name == 'secret-tool':
            self._run(['clear', 'service', self.service, 'account', self.account])
        else:
            self._run(['delete-generic-password', '-s', self.service, '-a', self.account])


class Migrating:
    """A store under the new names. An entry saved under an earlier name (the newest first: D378's, then
    D330's) is read once, saved under the new one and removed from the old place; signing out removes all."""

    def __init__(self, store, *olds):
        self.store, self.olds, self.name = store, olds, store.name

    def save(self, text):
        self.store.save(text)

    def load(self):
        text = self.store.load()
        if text is not None:
            return text
        for old in self.olds:
            try:
                text = old.load()
            except OSError:
                continue
            if text is None:
                continue
            try:
                self.store.save(text)
                old.delete()
            except OSError:
                pass  # read again from the old place next time; nothing is lost
            return text
        return None

    def delete(self):
        self.store.delete()
        for old in self.olds:
            try:
                old.delete()
            except OSError:
                pass


def system_store():
    """The operating system's credential store, or a MemoryStore when there is none."""
    try:
        if sys.platform == 'win32':
            return Migrating(WindowsStore(), WindowsStore(legacy.PREV_WINDOWS_TARGET), WindowsStore(legacy.WINDOWS_TARGET))
        if sys.platform == 'darwin' and shutil.which('security'):
            exe = shutil.which('security')
            return Migrating(CommandStore('keychain', exe), CommandStore('keychain', exe, service=legacy.PREV_KEYCHAIN_SERVICE),
                             CommandStore('keychain', exe, service=legacy.KEYCHAIN_SERVICE))
        exe = shutil.which('secret-tool')
        if exe:
            probe = subprocess.run([exe, 'lookup', 'service', 'desmou-probe', 'account', 'none'], capture_output=True, timeout=10)
            if probe.returncode in (0, 1) and b'org.freedesktop' not in probe.stderr:
                return Migrating(CommandStore('secret-tool', exe), CommandStore('secret-tool', exe, service=legacy.PREV_SECRET_SERVICE),
                                 CommandStore('secret-tool', exe, service=legacy.SECRET_SERVICE))
    except (OSError, subprocess.SubprocessError, AttributeError):
        pass
    return MemoryStore()


class Credentials:
    """The signed-in person's GitHub credential: {method, access, refresh, expires_at,
    refresh_expires_at, login, client_id}. Only `public()` reaches the page."""

    def __init__(self, store=None):
        self.store = store if store is not None else system_store()
        self.lock = threading.Lock()
        self._cached = None
        self._loaded = False

    def _read(self):
        if not self._loaded:
            try:
                text = self.store.load()
                self._cached = json.loads(text) if text else None
            except (OSError, ValueError):
                self._cached = None
            self._loaded = True
        return self._cached

    def set(self, value):
        with self.lock:
            text = json.dumps(value, separators=(',', ':'))
            try:
                self.store.save(text)
                where = self.store.name
            except (OSError, ValueError):
                where = 'memory'  # kept until DesMou stops; the page says so
            self._cached, self._loaded = dict(value, where=where), True

    def clear(self):
        with self.lock:
            try:
                self.store.delete()
            except OSError:
                pass
            self._cached, self._loaded = None, True

    def token(self, http=None):
        """A usable access token (refreshed when expired and possible), or None."""
        with self.lock:
            value = self._read()
        if not value:
            return None
        if value.get('expires_at') and value['expires_at'] - 60 < time.time():
            if value.get('refresh') and value.get('client_id') and (value.get('refresh_expires_at') or 0) > time.time():
                fresh = refresh(value['client_id'], value['refresh'], http)
                self.set({**value, **fresh})
                return fresh['access']
            return None
        return value['access']

    def stored_access(self):
        """The stored access token as it is, never refreshed (no network): D404 only uses it to name whose GitHub count to show."""
        with self.lock:
            value = self._read()
        return value.get('access') if value else None

    def public(self):
        with self.lock:
            value = self._read()
        if not value:
            return {'signed_in': False, 'store': self.store.name}
        return {'signed_in': True, 'method': value.get('method'), 'login': value.get('login'), 'expires_at': value.get('expires_at'),
                'store': value.get('where', self.store.name)}
