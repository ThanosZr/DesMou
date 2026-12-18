"""Smoke-only timing markers, no URLs, tokens, profile paths or payloads."""
import threading
import time


class StartupProfile:
    def __init__(self):
        self._lock = threading.Lock()
        self._times = {}
        self.usable = threading.Event()
        self.failure = None
        self._claim_margin = None

    def claim(self, remaining):
        """One matched ticket, at its actual monotonic expiry check."""
        with self._lock:
            if self._claim_margin is None:
                self._claim_margin = remaining
                self._times['claim_checked'] = time.perf_counter()

    def fail(self, stage):
        if stage not in ('layout', 'catalogue', 'paint', 'bootstrap',
                         'paint_first_hidden', 'paint_second_hidden', 'paint_first_visible', 'paint_second_visible',
                         'catalogue_busy', 'catalogue_fetch', 'catalogue_http', 'catalogue_decode',
                         'catalogue_429', 'catalogue_503', 'catalogue_apply', 'catalogue_render',
                         'catalogue_views', 'catalogue_finish'):
            raise ValueError('invalid bootstrap stage')
        with self._lock:
            self.failure = stage

    def diagnostic(self, *, elapsed=False):
        # Capture a partial timeline before teardown. A late request cannot
        # complete an earlier failed measurement. Never emit raw clock values.
        with self._lock:
            result = {'markers': sorted(self._times), 'failure': self.failure}
            if elapsed and 'spawn' in self._times:
                if self._claim_margin is not None:
                    result['claim'] = 'in_time' if self._claim_margin >= 0 else 'expired'
                    result['claim_margin_ms'] = round(self._claim_margin * 1000, 2)
                else:
                    result['claim'] = 'unobserved'
                start = self._times['spawn']
                result['since_spawn_ms'] = {
                    key: round((stamp-start)*1000, 2)
                    for key, stamp in self._times.items() if key != 'spawn' and stamp >= start
                }
                result['elapsed_ms'] = round((time.perf_counter()-start)*1000, 2)
            return result

    def mark(self, name):
        if name not in ('spawn', 'form_shown', 'connection', 'first_get', 'document', 'asset', 'ready', 'usable'):
            raise ValueError('invalid startup marker')
        with self._lock:
            if name == 'asset':
                self._times['last_asset'] = time.perf_counter()
            elif name not in self._times:
                self._times[name] = time.perf_counter()

    def snapshot(self):
        with self._lock:
            t = dict(self._times)
            margin = self._claim_margin
        pairs = {'spawn_to_document_ms': ('spawn', 'document'),
                 'document_to_last_asset_ms': ('document', 'last_asset'),
                 'last_asset_to_ready_ms': ('last_asset', 'ready'),
                 'ready_to_usable_ms': ('ready', 'usable'),
                 'spawn_to_usable_ms': ('spawn', 'usable')}
        result = {}
        for name, (start, stop) in pairs.items():
            if start not in t or stop not in t or t[stop] < t[start]:
                raise ValueError('missing or inconsistent startup markers')
            result[name] = round((t[stop]-t[start])*1000, 2)
        if margin is not None:
            result['claim_margin_ms'] = round(margin * 1000, 2)
            result['spawn_to_claim_check_ms'] = round((t['claim_checked']-t['spawn'])*1000, 2)
        return result
