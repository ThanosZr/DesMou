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


if __name__ == '__main__': unittest.main()
