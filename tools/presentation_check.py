"""Exercise Entry/Home with local Chrome and Node Playwright, synthetic workspace only."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

from tools.browser_e2e import running_server
from tools.synthetic_cache import seed, offline_public_sources


def run():
    with tempfile.TemporaryDirectory() as tmp, offline_public_sources():
        root = Path(tmp)
        seed(root)
        for phase in ('first', 'restart'):
            with running_server(root) as server:
                if os.environ.get('DESMOU_HD_FIXTURE'):
                    master = Path(os.environ['DESMOU_HD_FIXTURE'])
                    server.hd_flight.download = lambda: master.open('rb')
                subprocess.run(['node', str(Path(__file__).with_suffix('.js'))],
                               input=json.dumps(dict(origin=server.origin, secret=server.secret, phase=phase)),
                               text=True, timeout=160, check=True)


if __name__ == '__main__':
    run()
