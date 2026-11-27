"""Bounded, session-local cancellation IDs for static PDF previews."""
import re
import threading
import time


def valid_id(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{32}', value) is not None


class PDFRequests:
    def __init__(self, capacity=256, ttl=30, clock=time.monotonic):
        self._lock = threading.Lock()
        self._records = {}
        self._capacity, self._ttl, self._clock = capacity, ttl, clock

    def _prune(self, now):
        for key, (_, expiry) in list(self._records.items()):
            if expiry is not None and expiry <= now:
                del self._records[key]

    def start(self, key):
        if not valid_id(key):
            raise ValueError('invalid preview request ID')
        with self._lock:
            self._prune(self._clock())
            if key in self._records:
                return None
            if len(self._records) >= self._capacity:
                raise OverflowError('preview request capacity')
            event = threading.Event()
            self._records[key] = (event, None)
            return event

    def cancel(self, key):
        if not valid_id(key):
            raise ValueError('invalid preview request ID')
        with self._lock:
            now = self._clock()
            self._prune(now)
            record = self._records.get(key)
            if record is not None:
                event, expiry = record
                event.set()
                return expiry is None
            if len(self._records) >= self._capacity:
                raise OverflowError('preview request capacity')
            event = threading.Event()
            event.set()
            self._records[key] = (event, now + self._ttl)
            return False

    def finish(self, key, event):
        with self._lock:
            if self._records.get(key) != (event, None):
                return
            if event.is_set():
                self._records[key] = (event, self._clock() + self._ttl)
            else:
                del self._records[key]
