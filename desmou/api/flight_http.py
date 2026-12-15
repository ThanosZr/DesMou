"""Optional Sirtaki master. Only an explicit main-session action may install the pinned file."""
import hashlib
import os
from pathlib import Path
import tempfile
import threading
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler

from desmou.api.scene_assets_http import _empty_body
from desmou.library import WorkspacePaths, default_root, directory

NAME = 'DesMou-Sirtaki-Final.mp4'
URL = 'https://github.com/ThanosZr/DesMou/releases/download/sirtaki-video-v1/' + NAME
MEDIA = '/ocean-drive/media/sirtaki-1080.mp4'
SIZE = 71241984
SHA256 = 'dce252cb955e8856dc6dbaf1f13caeccc9c19cd1ceb85371634d9ecd52320445'
CHUNK = 256 * 1024


class ReleaseRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        dest = urlsplit(newurl)
        if dest.scheme != 'https' or dest.netloc not in ('release-assets.githubusercontent.com',
                                                        'objects.githubusercontent.com'):
            raise ValueError('unexpected release redirect')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class FlightCache:
    def __init__(self, root=None):
        self.paths = WorkspacePaths(Path(root if root is not None else default_root()).absolute())
        self.path = self.paths.public_cache / 'assets' / 'sirtaki-video-v1' / NAME
        self.lock = threading.Lock()
        self.install_lock = threading.Lock()
        self.verified = None

    @staticmethod
    def fingerprint(stream):
        st = os.fstat(stream.fileno())
        return st.st_dev, st.st_ino, st.st_mtime_ns, st.st_ctime_ns, st.st_size

    def open_verified(self):
        # Verify the same descriptor we serve. Recheck on changes and after restart.
        with self.lock:
            stream = self.path.open('rb')
            try:
                key = self.fingerprint(stream)
                if key != self.verified:
                    if key[-1] != SIZE:
                        raise FileNotFoundError
                    digest = hashlib.sha256()
                    for block in iter(lambda: stream.read(CHUNK), b''):
                        digest.update(block)
                    if digest.hexdigest() != SHA256 or key != self.fingerprint(stream):
                        raise FileNotFoundError
                    stream.seek(0)
                    self.verified = key
                return stream
            except Exception:
                stream.close()
                raise

    def installed(self):
        try:
            with self.open_verified():
                return True
        except OSError:
            return False

    def download(self):
        return build_opener(ReleaseRedirect()).open(URL, timeout=30)

    def install(self, source=None):
        if not self.install_lock.acquire(blocking=False):
            return False
        try:
            directory(self.paths.root)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=self.path.parent) as temp:
                target = Path(temp) / NAME
                with target.open('xb') as out:
                    if source is None:
                        with self.download() as response:
                            self.copy(response, out)
                            if response.read(1):
                                raise ValueError('long response')
                    else:
                        self.copy(source, out)
                with self.lock:
                    target.replace(self.path)
                    self.verified = None
                return True
        finally:
            self.install_lock.release()

    @staticmethod
    def copy(source, out):
        remaining, digest = SIZE, hashlib.sha256()
        while remaining:
            block = source.read(min(remaining, CHUNK))
            if not block:
                raise ValueError('short file')
            digest.update(block)
            out.write(block)
            remaining -= len(block)
        if digest.hexdigest() != SHA256:
            raise ValueError('wrong video')


def handle(handler, method):
    path = handler.path
    if not (method == 'GET' and path == '/api/flight-hd' or
            method == 'POST' and path in ('/api/flight-hd/install', '/api/flight-hd/import')):
        return False
    if getattr(handler, 'window_context', None) is not None:
        handler.deny(403)
        return True
    cache = handler.server.hd_flight
    try:
        if method == 'GET':
            handler.reply(200, {'installed': cache.installed()})
            return True
        source = None
        if path.endswith('/import'):
            if (handler.headers.get_all('Transfer-Encoding') or handler.one('Content-Length') != str(SIZE)
                    or handler.one('Content-Type') != 'video/mp4'):
                handler.deny(400)
                return True
            source = handler.rfile
        else:
            _empty_body(handler)
        if cache.install(source):
            handler.reply(200, {'installed': True})
        else:
            handler.deny(409)
    except (ValueError, RecursionError, TypeError):
        handler.deny(400)
    except OSError:
        handler.deny(503)
    return True
