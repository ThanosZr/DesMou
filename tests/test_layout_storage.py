import tempfile
import unittest
from pathlib import Path
from uuid import uuid4
from desmou.api.layout import LayoutAPI
from desmou.core.docking import CURRENT_ID, MAX_PRESETS, default_layout
from desmou.library import Library, RevisionConflict


class LayoutStorage(unittest.TestCase):
    def test_restart_preset_revision_and_backup(self):
        with tempfile.TemporaryDirectory() as root:
            service = LayoutAPI(root)
            self.assertEqual(service.read()['status'], 'default')
            layout = default_layout()
            layout['split'] = 65
            current = service.write({'id': CURRENT_ID, 'expected': None, 'value': layout})
            preset = str(uuid4())
            layout['name'] = 'Study'
            saved = service.write({'id': preset, 'expected': None, 'value': layout})
            reopened = LayoutAPI(root)
            result = reopened.read()
            self.assertEqual(result['current']['split'], 65)
            self.assertEqual(result['revision'], current['revision'])
            self.assertEqual(result['presets'][0]['value']['name'], 'Study')
            self.assertFalse((Path(root) / 'cache').exists())
            self.assertFalse((Path(root) / 'portable').exists())
            self.assertFalse((Path(root) / 'community').exists())
            with self.assertRaises(RevisionConflict):
                reopened.write({'id': CURRENT_ID, 'expected': None, 'value': default_layout()})
            backup = reopened.library.backup()
            restored_root = Path(root) / 'restored'
            Library.restore(backup, restored_root)
            self.assertEqual(LayoutAPI(restored_root).read(), result)
            reopened.write({'id': preset, 'expected': saved['revision'], 'value': None})
            self.assertEqual(reopened.read()['presets'], [])
            reopened.write({'id': CURRENT_ID, 'expected': current['revision'], 'value': default_layout()})
            self.assertEqual(reopened.read()['current']['split'], 50)

    def test_legacy_preserved_and_explicit_reset(self):
        with tempfile.TemporaryDirectory() as root:
            service = LayoutAPI(root)
            legacy = {'schema_version': 1, 'name': 'Legacy', 'views': [], 'active_view': None}
            row = service.library.save('layout', CURRENT_ID, legacy)
            result = service.read()
            self.assertEqual(result['status'], 'unsupported')
            self.assertEqual(result['current'], default_layout())
            self.assertEqual(service.library.get('layout', CURRENT_ID).value, legacy)
            service.write({'id': CURRENT_ID, 'expected': row.revision, 'value': default_layout()})
            self.assertEqual(service.read()['status'], 'saved')
            self.assertEqual(len(service.library.history('layout', CURRENT_ID)), 2)

    def test_invalid_request_and_preset_limit(self):
        with tempfile.TemporaryDirectory() as root:
            service = LayoutAPI(root)
            for i in range(MAX_PRESETS):
                service.write({'id': str(uuid4()), 'expected': None, 'value': default_layout()})
            with self.assertRaises(ValueError):
                service.write({'id': str(uuid4()), 'expected': None, 'value': default_layout()})
            with self.assertRaises(ValueError):
                service.write({'id': CURRENT_ID, 'expected': None, 'value': None})
            with self.assertRaises(ValueError):
                service.write({'id': '../layout', 'expected': None, 'value': default_layout()})
            corrupt = default_layout()
            corrupt['split'] = 99
            with self.assertRaises(ValueError):
                service.write({'id': CURRENT_ID, 'expected': None, 'value': corrupt})
            self.assertEqual(service.read()['status'], 'default')


if __name__ == '__main__':
    unittest.main()
