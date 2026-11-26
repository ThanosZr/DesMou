"""Repeatable synthetic readiness and scheduler latency baseline, no external data."""
import argparse
import json
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from desmou.api.server import Server
from desmou.workers.scheduler import Scheduler, TERMINAL


def report(samples):
    values = sorted(samples)
    return {'samples': len(values), 'p50_ms': round(statistics.median(values)*1000, 3),
            'p95_ms': round(values[(95*len(values)+99)//100-1]*1000, 3)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--samples', type=int, default=100)
    n = parser.parse_args().samples
    if not 1 <= n <= 1000:
        parser.error('samples must be 1..1000')
    tracemalloc.start()
    start = []
    for _ in range(n):
        t = time.perf_counter()
        server = Server()
        start.append(time.perf_counter()-t)
        server.server_close()
        server.scheduler.close()
    s = Scheduler({'echo': lambda payload, ctx: payload, 'wait': lambda payload, ctx: ctx.wait(1)}, history=64)
    jobs, cancellations = [], []
    try:
        for _ in range(n):
            t = time.perf_counter()
            key = s.submit('echo', 'bench', 1, {'value': 42})
            while s.status(key)['state'] not in TERMINAL:
                time.sleep(.001)
            jobs.append(time.perf_counter()-t)
            key = s.submit('wait', 'bench', 1, {})
            while s.status(key)['state'] == 'queued':
                time.sleep(.001)
            t = time.perf_counter()
            s.cancel(key)
            while s.status(key)['state'] not in TERMINAL:
                time.sleep(.001)
            cancellations.append(time.perf_counter()-t)
    finally:
        s.close()
    _, peak = tracemalloc.get_traced_memory()
    print(json.dumps({'platform': platform.platform(), 'python': platform.python_version(),
                      'server_init': report(start), 'submit_to_observed_result': report(jobs),
                      'cancel_to_observed_terminal': report(cancellations), 'peak_python_bytes': peak}, indent=2))


if __name__ == '__main__':
    main()
