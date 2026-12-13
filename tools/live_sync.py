"""Explicit live accountless read-only sync; temporary cache, no runtime credentials.

Separate from browser UI acceptance. Prints a redacted reason when the public source is
unavailable (rate limit, timeout, network, HTTP status) instead of a generic failure.
Exit status: 0 passed, 3 public source unavailable, 1 any other failure.
"""
import json
import sys
import tempfile
import time

from desmou.sync import PublicTransport, SyncService, Unavailable


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


class Context:
    def checkpoint(self, progress=None):
        pass

    def wait(self, seconds):
        time.sleep(seconds)

    def commit(self, action):
        action()


class Offline(PublicTransport):
    def head(self, *args, **kwargs):
        raise Unavailable('controlled offline replay')


def main(argv=None):
    # --annotate-unavailable: CI mode. An unreachable or rate-limited public source is
    # reported as a GitHub warning with its redacted reason and does not count as a pass;
    # integrity or logic failures still fail the step.
    annotate = '--annotate-unavailable' in (sys.argv[1:] if argv is None else argv)
    with tempfile.TemporaryDirectory() as root:
        service = SyncService(root)
        transport = service.transport
        start = time.perf_counter()
        try:
            first = service.sync({}, Context(), allow_offline=False)
            require(not first['offline'] and first['courses'] > 0 and first['exams'] > 0, 'first live source sync')
            # The normal desktop fallback would hide the transport exception
            # after the first snapshot. Require a live read for both probes.
            second = service.sync({}, Context(), allow_offline=False)
            require(not second['offline'], 'incremental live sync')
        except Unavailable as exc:
            reset = transport.rate_limit_reset
            print(json.dumps({'live_public_read': 'unavailable', 'reason': str(exc), 'failure': transport.failure,
                              'rate_limit_reset_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(reset)) if reset else None,
                              'elapsed_ms': round((time.perf_counter() - start) * 1000, 2)}), flush=True)
            if annotate:
                print(f'::warning title=Live public read unavailable::{transport.failure or "unknown"}: {exc}', flush=True)
                return 0
            return 3
        old = service.cache.snapshot(first['snapshot'])
        catalogue, exams, folders, artifacts, _ = service.catalogue(old)
        require(all(e.identity(catalogue) for e in exams), 'exam identities')
        require(all(catalogue.resolve('guide', x).startswith('unresolved:') for x in ('3.1.3340.4', '3.1.3340.5', '3.1.3342.4', '3.1.3342.5')),
                'quarantined historical identities')
        service._transport = Offline()
        fallback = service.sync({}, Context())
        require(fallback == {'snapshot': second['snapshot'], 'offline': True}, 'last good offline fallback')
        print(json.dumps({'live_public_read': 'passed', 'courses': first['courses'], 'exams': first['exams'],
                          'folders': first['folders'], 'artifacts': first['artifacts'], 'second_refresh': 'passed',
                          'offline_recovery': 'passed', 'elapsed_ms': round((time.perf_counter() - start) * 1000, 2)}))
        return 0


if __name__ == '__main__':
    sys.exit(main())
