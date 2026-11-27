import subprocess
import sys
import time
import unittest

try:
    import psutil  # optional test dependency (browser/portable CI install it)
except ImportError:  # pragma: no cover - foundation CI has no third-party packages
    psutil = None


class Fake:
    def __init__(self, name, *args):
        self._name, self._args = name, [name, *args]

    def name(self):
        return self._name

    def cmdline(self):
        return self._args


@unittest.skipIf(psutil is None, 'psutil not installed')
class ProcessTreeTest(unittest.TestCase):
    def test_roles_from_names_and_switches_only(self):
        from tools.process_tree import role
        cases = [
            (Fake('chrome'), 'browser'),
            (Fake('chrome.exe', '--type=renderer', '--renderer-client-id=7'), 'renderer'),
            (Fake('Google Chrome Helper (Renderer)', '--type=renderer', '--extension-process'), 'renderer:extension'),
            (Fake('chrome', '--type=renderer', '--top-chrome-webui', '--renderer-client-id=5'), 'renderer:top_chrome'),
            (Fake('chrome', '--type=gpu-process'), 'gpu'),
            (Fake('msedge.exe', '--type=utility', '--utility-sub-type=network.mojom.NetworkService'), 'utility:network'),
            (Fake('chromium', '--type=utility', '--utility-sub-type=storage.mojom.StorageService'), 'utility:storage'),
            (Fake('chrome', '--type=zygote'), 'zygote'),
            (Fake('chrome_crashpad_handler', '--type=crashpad-handler'), 'crashpad'),
            (Fake('chrome-headless-shell', '--type=renderer'), 'renderer'),
            (Fake('python3', '-I', '/x/desmou/api/pdf_worker.py', '1', '100'), 'pdf_worker'),
            (Fake('python.exe', '-I', 'C:\\x\\pdf_wasm_worker.py', 'compile'), 'pdf_worker'),
            (Fake('python3', '-m', 'tools.window_soak'), 'python'),
            (Fake('node', 'cli.js', 'run-driver'), 'driver'),
            (Fake('Xvfb', ':99'), 'other'),
        ]
        for proc, expected in cases:
            self.assertEqual(role(proc), expected, proc.cmdline())

    def test_real_tree_counts_memory_and_peak(self):
        from tools.process_tree import PeakSampler, delta, sample
        import os
        before = sample([os.getpid()])
        # A child whose command line ends like a PDF worker's; it only sleeps.
        child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)', 'pdf_worker.py'])
        try:
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline and not psutil.Process(os.getpid()).children():
                time.sleep(.02)
            with PeakSampler([os.getpid()], interval=.02) as peak:
                time.sleep(.2)
            during = sample([os.getpid()])
            self.assertEqual(during['by_role'].get('pdf_worker'), 1)
            self.assertGreaterEqual(during['processes'], 2)
            self.assertGreater(during['rss_by_role_kib']['pdf_worker'], 0)
            self.assertEqual(delta(before, during).get('pdf_worker'), 1)
            self.assertGreaterEqual(peak.peak['samples'], 2)
            self.assertEqual(peak.peak['count_by_role']['pdf_worker'], 1)
            self.assertGreater(peak.peak['single_rss_by_role_kib']['pdf_worker'], 0)
            self.assertGreaterEqual(peak.peak['tree_rss_kib'], during['rss_by_role_kib']['pdf_worker'])
            only = sample([os.getpid()], include={'pdf_worker'})
            self.assertEqual((only['processes'], list(only['by_role'])), (1, ['pdf_worker']))
            # Only roles and sizes leave the sampler: no command line or path text.
            self.assertNotIn('sleep', repr(during))
        finally:
            child.kill()
            child.wait()
        after = sample([os.getpid()])
        self.assertNotIn('pdf_worker', after['by_role'])
        if sys.platform.startswith('linux'):
            self.assertIsNotNone(after['pss_kib'])


if __name__ == '__main__':
    unittest.main()
