"""Developer-only measured process-to-authenticated-app readiness (Linux/Xvfb, Windows, macOS).

Each sample is one `run.py --smoke-browser` start of the production --app window with a
fresh browser profile (the launcher always creates one) and a fresh empty data root on
every platform, passed as DESMOU_SMOKE_DATA_ROOT (read only by the smoke check). The
environment is otherwise left as it is: overriding LOCALAPPDATA hid a per-user Chrome on
Windows, and on macOS the samples used, and wrote into, the account's private data root
(iteration 08 review R-14).
"""
import argparse
import json
import math
import os
import platform
import queue
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from tools.docking_e2e import distribution


# Only successful profiled --app starts enter a batch. Keep the contract
# explicit so an unknown marker cannot silently replace a required phase.
APP_PHASES = frozenset({
    'browser_discovery_ms', 'server_initialization_ms', 'server_thread_ms',
    'profile_creation_ms', 'browser_spawn_ms', 'authenticated_ready_wait_ms',
    'spawn_to_document_ms', 'document_to_last_asset_ms', 'last_asset_to_ready_ms',
    'ready_to_usable_ms', 'spawn_to_usable_ms', 'ready_to_shutdown_ms',
    'server_shutdown_ms', 'browser_shutdown_ms', 'profile_cleanup_ms',
    'claim_margin_ms', 'spawn_to_claim_check_ms',
})


def validate_phases(phases):
    if (type(phases) is not dict or phases.keys() != APP_PHASES
            or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in phases.values())):
        raise ValueError('invalid startup phase profile')
    if (phases['spawn_to_usable_ms'] < max(phases['ready_to_usable_ms'], phases['spawn_to_claim_check_ms'])
            or phases['claim_margin_ms'] > 30000):
        raise ValueError('inconsistent startup timings')


def measure_start(sample_root, batch, iteration, extra_env=None):
    """One fresh-profile, fresh-data-root start of run.py --smoke-browser; returns the sample.

    Ready is the first stdout line; lifetime ends at process exit; the launcher prints its
    redacted phase profile (DESMOU_STARTUP_PROFILE=1) after shutdown.
    """
    os.makedirs(sample_root, exist_ok=True)
    env = dict(os.environ, DESMOU_STARTUP_PROFILE='1', DESMOU_SMOKE_DATA_ROOT=os.path.abspath(sample_root), **(extra_env or {}))
    start = time.perf_counter()
    proc = subprocess.Popen([sys.executable, '-u', 'run.py', '--smoke-browser'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, text=True)
    lines = queue.Queue()
    def read_lines():
        for line in proc.stdout:
            lines.put((time.perf_counter(), line.strip()))
        lines.put((time.perf_counter(), None))
    reader = threading.Thread(target=read_lines, daemon=True)
    reader.start()
    try:
        timestamp, line = lines.get(timeout=30)
        if line != 'DesMou browser readiness confirmed':
            # Only output our structured redacted diagnostic, never browser stderr.
            diagnostic = json.loads(line) if line and line.startswith('{') else {'failure':'no readiness output'}
            print(json.dumps({'startup_failure':diagnostic,'batch':batch,'iteration':iteration}), flush=True)
            raise RuntimeError('actual application window did not become ready')
        ready = (timestamp-start)*1000
        if proc.wait(timeout=20) != 0: raise RuntimeError('application shutdown failed')
        lifetime = (time.perf_counter()-start)*1000
        phases = json.loads(lines.get(timeout=2)[1])['launch_phases_ms']
        validate_phases(phases)
        return {'batch':batch,'iteration':iteration, 'ready_ms':round(ready,2),
                'lifetime_ms':round(lifetime,2), 'teardown_ms':round(lifetime-ready,2), 'launch_phases_ms':phases}
    finally:
        if proc.poll() is None: proc.kill(); proc.wait()
        reader.join(timeout=2)
        proc.stdout.close()


def profile_batch(batch, count=20):
    samples = []
    with tempfile.TemporaryDirectory(prefix='desmou-startup-', ignore_cleanup_errors=True) as root:
        # Canonicalize only our new parent. On macOS /var can alias /private/var.
        # Each numbered child must still start empty. PublicCache rejects links.
        parent = Path(root).resolve(strict=True)
        for index in range(count):
            # Each sample has a separate empty data root as well as a fresh browser profile.
            sample = measure_start(str(parent / str(index)), batch, index+1)
            samples.append(sample)
            print(json.dumps({'startup_sample':sample}), flush=True)
    values = [s['ready_ms'] for s in samples]
    lifetime = [s['lifetime_ms'] for s in samples]
    print(json.dumps({'batch':batch,'app_process_to_ready':distribution(values),'app_process_lifetime':distribution(lifetime),'raw_samples':samples,'phase_distributions':{key:distribution([s['launch_phases_ms'][key] for s in samples]) for key in samples[0]['launch_phases_ms']},'fresh_browser_profiles':True,'fresh_data_roots':True,'platform':platform.platform(),'python':platform.python_version()}))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--batches', type=int, default=2)
    parser.add_argument('--samples', type=int, default=20)
    args = parser.parse_args(argv)
    if not 1 <= args.batches <= 5 or not 1 <= args.samples <= 50:
        parser.error('out of range')
    # Repeat the exact protocol on the same runner. Two fresh-profile batches
    # are not proof of a cold OS cache, but help separate one-off stalls.
    for batch in range(1, args.batches + 1):
        profile_batch(batch, args.samples)


if __name__ == '__main__': main()
