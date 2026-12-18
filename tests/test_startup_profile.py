import unittest
from unittest.mock import patch
from desmou.api.startup_profile import StartupProfile


class Profile(unittest.TestCase):
    def test_phases(self):
        p = StartupProfile()
        with patch('desmou.api.startup_profile.time.perf_counter', side_effect=[1, 2, 3, 4, 5, 6]):
            for name in ('spawn', 'document', 'asset', 'asset', 'ready', 'usable'):
                p.mark(name)
        # Failure-only connection evidence must not change the D571 fields.
        p.mark('connection')
        p.mark('first_get')
        self.assertEqual(p.snapshot(), {'spawn_to_document_ms': 1000,
                         'document_to_last_asset_ms': 2000, 'last_asset_to_ready_ms': 1000,
                         'ready_to_usable_ms': 1000, 'spawn_to_usable_ms': 5000})

    def test_initial_claim_at_deadline_is_not_overwritten(self):
        p = StartupProfile()
        p.mark('spawn')
        p.mark('document')
        p.mark('asset')
        p.claim(0)
        p.claim(-1)
        p.mark('ready')
        p.mark('usable')
        self.assertEqual(p.diagnostic(elapsed=True)['claim'], 'in_time')
        self.assertEqual(p.snapshot()['claim_margin_ms'], 0)
        self.assertGreaterEqual(p.snapshot()['spawn_to_claim_check_ms'], 0)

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

    def test_paint_callback_and_visibility_are_closed_categories(self):
        p = StartupProfile()
        for frame in ('first', 'second'):
            for visibility in ('visible', 'hidden'):
                key = 'paint_' + frame + '_' + visibility
                p.fail(key)
                self.assertEqual(p.diagnostic()['failure'], key)
        for key in ('paint_third_visible', 'paint_first_url', 'paint_first_hidden_private'):
            with self.assertRaises(ValueError):
                p.fail(key)

    def test_redacted_diagnostic(self):
        p = StartupProfile(); p.mark('spawn'); p.fail('paint')
        self.assertEqual(p.diagnostic(), {'markers':['spawn'],'failure':'paint'})
        with self.assertRaises(ValueError): p.fail('arbitrary text')

    def test_partial_timeline_has_only_observed_offsets_and_survives_late_requests(self):
        for count in range(5):
            with self.subTest(count=count):
                p = StartupProfile()
                with patch('desmou.api.startup_profile.time.perf_counter',
                           side_effect=[100, 101, 102, 103, 104, 105]):
                    p.mark('spawn')
                    for key in ('document', 'asset', 'ready', 'usable')[:count]:
                        p.mark(key)
                    data = p.diagnostic(elapsed=True)
                observed = ('document', 'last_asset', 'ready', 'usable')[:count]
                self.assertEqual(data['elapsed_ms'], (count+1)*1000)
                self.assertEqual(data['since_spawn_ms'],
                                 {key: (i+1)*1000 for i, key in enumerate(observed)})
                if count < 4:
                    with self.assertRaises(ValueError):
                        p.snapshot()
                p.fail('paint')
                p.mark('asset')
                self.assertEqual(data['markers'], sorted(['spawn', *observed]))
                self.assertIsNone(data['failure'])
                self.assertEqual(data['since_spawn_ms'].get('last_asset'), 2000 if count >= 2 else None)

    def test_reject_arbitrary_marker_names(self):
        p = StartupProfile()
        for value in (None, 'ticket', 'asset/private', 'url', ['ready']):
            with self.assertRaises(ValueError):
                p.mark(value)
        self.assertEqual(p.diagnostic(elapsed=True), {'markers': [], 'failure': None})

    def test_benchmark_rejects_missing_replaced_and_impossible_measurements(self):
        from tools.startup_benchmark import APP_PHASES, validate_phases
        valid = dict.fromkeys(APP_PHASES, 1)
        validate_phases(valid)
        for key in APP_PHASES:
            with self.subTest(key=key):
                missing = valid.copy()
                del missing[key]
                with self.assertRaises(ValueError):
                    validate_phases(missing)
                with self.assertRaises(ValueError):
                    validate_phases(dict(missing, unrecognized_ms=1))
        for value in (True, '1', None, -1, float('nan'), float('inf'), 30001):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_phases(dict(valid, claim_margin_ms=value))
        for late in ('ready_to_usable_ms', 'spawn_to_claim_check_ms'):
            with self.subTest(late=late), self.assertRaises(ValueError):
                validate_phases({**valid, late: 2})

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
