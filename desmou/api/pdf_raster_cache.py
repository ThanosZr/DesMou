"""Session-local bounded LRU of validated raster responses, never PDF source bytes."""
from collections import OrderedDict
from hashlib import sha256
from threading import Lock

from desmou.api.pdf_preview import MAX_PNG, PNG, validate_parameters
from desmou.api.pdf_process import RenderCancelled


class RasterCache:
    def __init__(self, max_entries=64, max_bytes=64*1024*1024):
        if type(max_entries) is not int or max_entries < 0 or type(max_bytes) is not int or max_bytes < 0:
            raise ValueError('invalid cache limits')
        self._entries = OrderedDict()
        self._lock = Lock()
        self._max_entries = max_entries
        self._max_bytes = max_bytes
        self._bytes = self._hits = self._misses = self._evictions = 0
        self._generation = 0

    def clear(self):
        with self._lock:
            self._entries.clear()
            self._bytes = 0
            self._generation += 1

    def stats(self):
        with self._lock:
            return {'entries':len(self._entries), 'png_bytes':self._bytes,
                    'hits':self._hits, 'misses':self._misses, 'evictions':self._evictions}

    @staticmethod
    def _check(cancelled):
        if cancelled():
            raise RenderCancelled('PDF request cancelled')

    def get_or_render(self, data, page, zoom, renderer, cancelled=lambda: False):
        validate_parameters(data, page, zoom)
        self._check(cancelled)
        key = (sha256(data).digest(), page, zoom)
        with self._lock:
            generation = self._generation
            record = self._entries.get(key)
            if record is not None:
                self._entries.move_to_end(key)
                self._hits += 1
            else:
                self._misses += 1
        if record is not None:
            self._check(cancelled)
            count, actual, png = record
            return {'pages':count,'page':actual,'png':png}
        # Do not hold the lock during the disposable process. Concurrent misses
        # remain independently cancellable and share the existing admission limit.
        result = renderer(data, page, zoom, cancelled=cancelled)
        self._check(cancelled)
        count, actual, png = result['pages'], result['page'], result['png']
        if (type(count) is not int or type(actual) is not int or
                not 1 <= actual <= count <= 100000 or actual != min(page, count) or
                not isinstance(png, bytes) or not 8 <= len(png) <= MAX_PNG or not png.startswith(PNG)):
            raise OSError('invalid raster result')
        if self._max_entries and len(png) <= self._max_bytes:
            with self._lock:
                if generation == self._generation:
                    old = self._entries.pop(key, None)
                    if old is not None:
                        self._bytes -= len(old[2])
                    while self._entries and (len(self._entries) >= self._max_entries or self._bytes + len(png) > self._max_bytes):
                        _, removed = self._entries.popitem(last=False)
                        self._bytes -= len(removed[2])
                        self._evictions += 1
                    self._entries[key] = (count, actual, png)
                    self._bytes += len(png)
        self._check(cancelled)
        return {'pages':count,'page':actual,'png':png}
