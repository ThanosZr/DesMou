"""Developer-only measured process-to-authenticated-app readiness, Linux/Xvfb."""
import json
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


def measure_start(sample_root, batch, iteration, extra_env=None):
    """One fresh-profile, fresh-data-root start of run.py --smoke-browser; returns the sample.

    Ready is the first stdout line; lifetime ends at process exit; the launcher prints its
    redacted phase profile (DESMOU_STARTUP_PROFILE=1) after shutdown.
    """
    env = dict(os.environ, XDG_DATA_HOME=sample_root, DESMOU_STARTUP_PROFILE='1', **(extra_env or {}))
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
        assert len(phases) == 15 and all(v >= 0 for v in phases.values())
        assert phases['spawn_to_usable_ms'] >= phases['ready_to_usable_ms']
        return {'batch':batch,'iteration':iteration, 'ready_ms':round(ready,2),
                'lifetime_ms':round(lifetime,2), 'teardown_ms':round(lifetime-ready,2), 'launch_phases_ms':phases}
    finally:
        if proc.poll() is None: proc.kill(); proc.wait()
        reader.join(timeout=2)
        proc.stdout.close()


def profile_batch(batch):
    samples = []
    with tempfile.TemporaryDirectory(prefix='desmou-startup-') as root:
        for index in range(20):
            # Each sample has a separate empty data root as well as a fresh browser profile.
            sample = measure_start(str(Path(root) / str(index)), batch, index+1)
            samples.append(sample)
            print(json.dumps({'startup_sample':sample}), flush=True)
    values = [s['ready_ms'] for s in samples]
    lifetime = [s['lifetime_ms'] for s in samples]
    print(json.dumps({'batch':batch,'app_process_to_ready':distribution(values),'app_process_lifetime':distribution(lifetime),'raw_samples':samples,'phase_distributions':{key:distribution([s['launch_phases_ms'][key] for s in samples]) for key in samples[0]['launch_phases_ms']},'fresh_browser_profiles':True,'platform':platform.platform(),'python':platform.python_version()}))


def main():
    # Repeat the exact protocol on the same runner. Two fresh-profile batches
    # are not proof of a cold OS cache, but help separate one-off stalls.
    for batch in (1, 2):
        profile_batch(batch)


if __name__ == '__main__': main()
