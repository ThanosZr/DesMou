"""PDFs that the person opened from other people's published solutions (USER 08/12/2026).

They are public data from GitHub, not the person's: they never go into the private store
(``<root>/private/files``), never into a record, and the cache is bounded, so nothing piles up out of sight.
``<root>/community/files/<sha256>`` holds at most MAX_FILES files and MAX_TOTAL bytes, the least recently
opened going first. The viewer names such a file like a private one (``{file: sha256, name}``); the backend
looks it up by hash, never by a path.
"""
import hashlib
import os
from pathlib import Path
import re
from threading import RLock
from uuid import uuid4

from desmou.library import default_root, directory
from desmou.workflow.key import git_blob_sha

SHA = re.compile(r'[0-9a-f]{64}')
MAX_PDF = 32 * 1024 * 1024
MAX_FILES = 24
MAX_TOTAL = 256 * 1024 * 1024


class CommunityFiles:
    def __init__(self, root=None):
        self.folder = Path(root if root is not None else default_root()).absolute() / 'community' / 'files'
        self.lock = RLock()

    def _path(self, sha):
        path = self.folder / sha
        return path if path.is_file() and not path.is_symlink() else None

    def listed_pdf(self, blob, size, limit):
        """Reopen only a byte-for-byte match from the public cache, even offline.

        The caller has already checked the listed path and revision. Narrow
        candidates by length before paying to verify both digests. A corrupt
        file or absent listing size cannot produce a cache hit.
        """
        if type(size) is not int or not 0 < size <= min(MAX_PDF, limit):
            return None
        with self.lock:
            if not self.folder.is_dir() or self.folder.is_symlink():
                return None
            budget = MAX_TOTAL
            checked = 0
            for path in self.folder.iterdir():
                if not SHA.fullmatch(path.name) or path.is_symlink():
                    continue
                checked += 1
                if checked > MAX_FILES or budget < size:
                    break
                try:
                    if not path.is_file() or path.stat().st_size != size:
                        continue
                    budget -= size
                    data = self._verified(path, path.name, size)
                    if len(data) == size and git_blob_sha(data) == blob:
                        os.utime(path)
                        return path.name
                except (ValueError, OSError):
                    continue
        return None

    @staticmethod
    def _verified(path, sha, limit):
        with path.open('rb') as stream:
            data = stream.read(limit + 1)
        if len(data) > limit or hashlib.sha256(data).hexdigest() != sha or not re.match(br'%PDF-[12]\.[0-9]', data):
            raise ValueError('community file changed')
        return data

    def keep(self, data):
        """Store the bytes of a PDF under their SHA-256 and return it."""
        if type(data) is not bytes or not re.match(br'%PDF-[12]\.[0-9]', data) or len(data) > MAX_PDF:
            raise ValueError('not a PDF')
        sha = hashlib.sha256(data).hexdigest()
        with self.lock:
            directory(self.folder.parent)
            directory(self.folder)
            existing = self._path(sha)
            if existing is not None:
                try:
                    self._verified(existing, sha, len(data))
                except ValueError:
                    existing = None  # atomically repair a damaged cache entry
            if existing is None:
                part = self.folder / ('.' + sha + '.' + uuid4().hex + '.part')
                fd = os.open(part, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0), 0o600)
                try:
                    with os.fdopen(fd, 'wb') as out:
                        out.write(data)
                        out.flush()
                        os.fsync(out.fileno())
                    os.replace(part, self.folder / sha)
                except BaseException:
                    part.unlink(missing_ok=True)
                    raise
            else:
                os.utime(self.folder / sha)
            self._prune(keep=sha)
        return sha

    def pdf(self, sha):
        """The bytes of a kept PDF (KeyError: not kept, ValueError: invalid or changed)."""
        if type(sha) is not str or not SHA.fullmatch(sha):
            raise ValueError('invalid file reference')
        with self.lock:
            path = self._path(sha)
            if path is None:
                raise KeyError('community file not found')
            data = self._verified(path, sha, MAX_PDF)
            os.utime(path)
            return data

    def _prune(self, keep):
        files = []
        for path in self.folder.iterdir():
            if SHA.fullmatch(path.name) and path.is_file() and not path.is_symlink():
                info = path.stat()
                files.append((info.st_mtime_ns, path, info.st_size))
        files.sort(key=lambda f: f[0], reverse=True)  # newest first
        total = 0
        for index, (_, path, size) in enumerate(files):
            total += size
            if path.name != keep and (index >= MAX_FILES or total > MAX_TOTAL):
                path.unlink(missing_ok=True)
