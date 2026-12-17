import unittest
from unittest.mock import patch
from desmou.api.startup_profile import StartupProfile


class Profile(unittest.TestCase):
    def test_phases(self):
        p = StartupProfile()
        with patch('desmou.api.startup_profile.time.perf_counter', side_effect=[1, 2, 3, 4, 5, 6]):
            for name in ('spawn', 'document', 'asset', 'asset', 'ready', 'usable'):
                p.mark(name)
        self.assertEqual(p.snapshot(), {'spawn_to_document_ms': 1000,
                         'document_to_last_asset_ms': 2000, 'last_asset_to_ready_ms': 1000,
                         'ready_to_usable_ms': 1000, 'spawn_to_usable_ms': 5000})

    def test_missing_markers(self):
        with self.assertRaises(ValueError): StartupProfile().snapshot()

    def test_catalogue_diagnostic_allowlist(self):
        p = StartupProfile()
        for phase in ('busy', 'fetch', 'http', 'decode', '429', '503', 'apply', 'render', 'views', 'finish'):
            p.fail('catalogue_' + phase)
            self.assertEqual(p.diagnostic(), {'markers': [], 'failure': 'catalogue_' + phase})
        for bad in ('catalogue_401', 'catalogue_fetch: private detail', None, ['catalogue']):
            with self.assertRaises(ValueError):
                p.fail(bad)
        self.assertEqual(p.failure, 'catalogue_finish')

    def test_redacted_diagnostic(self):
        p = StartupProfile(); p.mark('spawn'); p.fail('paint')
        self.assertEqual(p.diagnostic(), {'markers':['spawn'],'failure':'paint'})
        with self.assertRaises(ValueError): p.fail('arbitrary text')

    def test_batch_uses_canonical_parent_and_distinct_empty_samples(self):
        from pathlib import Path
        import tempfile
        from tools import startup_benchmark as benchmark

        with tempfile.TemporaryDirectory() as root:
            parent = Path(root).resolve(strict=True)
            folder = parent / 'real'
            folder.mkdir()
            alias = parent / 'alias'
            try:
                alias.symlink_to(folder, target_is_directory=True)
            except OSError:
                # A noncanonical, valid path also exercises strict resolution on Windows.
                alias = str(folder / '..' / 'real')
            def start(path, batch, iteration):
                self.assertEqual(Path(path), folder / str(iteration-1))
                Path(path).mkdir()
                return dict(ready_ms=1, lifetime_ms=2, launch_phases_ms={'ready': 1})
            with patch.object(benchmark.tempfile, 'TemporaryDirectory') as tmp, \
                    patch.object(benchmark, 'measure_start', side_effect=start) as measure, patch('builtins.print'):
                tmp.return_value.__enter__.return_value = str(alias)
                benchmark.profile_batch(1)
                self.assertEqual(measure.call_count, 20)
                tmp.return_value.__enter__.return_value = str(parent / 'absent')
                with self.assertRaises(FileNotFoundError):
                    benchmark.profile_batch(2)
                self.assertEqual(measure.call_count, 20)


if __name__ == '__main__': unittest.main()
