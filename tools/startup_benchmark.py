"""Developer-only measured process-to-authenticated-app readiness, Linux/Xvfb."""
import json
import os
import platform
import select
import subprocess
import sys
import tempfile
import time
from tools.docking_e2e import distribution


def main():
    values, lifetime, samples = [], [], []
    with tempfile.TemporaryDirectory(prefix='desmou-startup-') as root:
        env = dict(os.environ, XDG_DATA_HOME=root, DESMOU_STARTUP_PROFILE='1')
        for index in range(20):
            start = time.perf_counter()
            proc = subprocess.Popen([sys.executable, '-u', 'run.py', '--smoke-browser'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, text=True)
            try:
                ready, _, _ = select.select([proc.stdout], [], [], 30)
                if not ready or proc.stdout.readline().strip() != 'DesMou browser readiness confirmed':
                    raise RuntimeError('actual application window did not become ready')
                values.append((time.perf_counter()-start)*1000)
                if proc.wait(timeout=20) != 0: raise RuntimeError('application shutdown failed')
                lifetime.append((time.perf_counter()-start)*1000)
                phases = json.loads(proc.stdout.readline())['launch_phases_ms']
                assert len(phases) == 15 and all(v >= 0 for v in phases.values())
                assert phases['spawn_to_usable_ms'] >= phases['ready_to_usable_ms']
                sample = {'iteration':index+1, 'ready_ms':round(values[-1],2),
                          'lifetime_ms':round(lifetime[-1],2), 'teardown_ms':round(lifetime[-1]-values[-1],2), 'launch_phases_ms':phases}
                samples.append(sample)
                print(json.dumps({'startup_sample':sample}), flush=True)
            finally:
                if proc.poll() is None: proc.kill(); proc.wait()
                proc.stdout.close()
    print(json.dumps({'app_process_to_ready':distribution(values),'app_process_lifetime':distribution(lifetime),'raw_samples':samples,'phase_distributions':{key:distribution([s['launch_phases_ms'][key] for s in samples]) for key in samples[0]['launch_phases_ms']},'fresh_browser_profiles':True,'platform':platform.platform(),'python':platform.python_version()}))


if __name__ == '__main__': main()
