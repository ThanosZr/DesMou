"""Model-based check of the v4 placement model (T006-A iteration 04; checks per piece part 2,
D160): random dock actions on the real web/docking.js (tests/docking_walk_js.js, synthetic
DOM), and every snapshot the client would save must pass the server's validator. A snapshot
the server refuses means that no later layout change is saved (web/docking.js dockFlush)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from desmou.core.docking import validate

ROOT = Path(__file__).resolve().parents[1]
SEEDS = range(1, 25)
STEPS = 400


@unittest.skipUnless(shutil.which('node'), 'node is needed for the JavaScript side')
class DockingWalkTest(unittest.TestCase):
    def test_every_saved_snapshot_is_valid_and_restorable(self):
        checked = 0
        for seed in SEEDS:
            run = subprocess.run(['node', str(ROOT / 'tests' / 'docking_walk_js.js'), str(seed), str(STEPS)],
                                 capture_output=True, text=True, encoding='utf-8', timeout=120)
            self.assertEqual(run.returncode, 0, 'seed %d: %s' % (seed, run.stderr[-2000:]))  # includes the restore round trip
            for line in run.stdout.splitlines():
                step = json.loads(line)
                try:
                    validate(step['snapshot'])
                except ValueError:
                    self.fail('seed %d step %d (%s, viewport %s): the server refuses the snapshot %s' % (
                        seed, step['step'], step['action'], step['viewport'], json.dumps(step['snapshot'])[:1500]))
                checked += 1
        self.assertEqual(checked, len(SEEDS) * STEPS)


if __name__ == '__main__':
    unittest.main()
