"""R1 (D311): what a source folder from before the rename left under desmou/ is moved once."""
from pathlib import Path
import io
import tempfile
import unittest
from unittest import mock

from desmou import legacy


class LegacyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.new = self.root / 'desmou'
        self.old = self.root / 'desmou'
        (self.new / 'api').mkdir(parents=True)
        (self.old / 'api').mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def fill_old(self):
        (self.old / 'api' / 'pdf-runtime' / 'pypdfium2').mkdir(parents=True)
        (self.old / 'api' / 'pdf-runtime' / 'pypdfium2' / '__init__.py').write_text('x', encoding='utf-8')
        (self.old / 'api' / 'pdfium.wasm').write_bytes(b'\0asm')
        (self.old / 'api' / 'pdfium-notices').mkdir()
        (self.old / 'api' / 'pdfium-notices' / 'LICENSE.md').write_text('l', encoding='utf-8')
        (self.old / 'model-runtime').mkdir()
        (self.old / 'model-runtime' / 'onnx.txt').write_text('m', encoding='utf-8')

    def test_moves_every_item_once(self):
        self.fill_old()
        done = legacy.migrate(self.new, self.old)
        self.assertEqual(done, [(item, 'moved') for item in legacy.ITEMS])
        self.assertEqual((self.new / 'api' / 'pdf-runtime' / 'pypdfium2' / '__init__.py').read_text(encoding='utf-8'), 'x')
        self.assertEqual((self.new / 'api' / 'pdfium.wasm').read_bytes(), b'\0asm')
        self.assertTrue((self.new / 'api' / 'pdfium-notices' / 'LICENSE.md').is_file())
        self.assertTrue((self.new / 'model-runtime' / 'onnx.txt').is_file())
        for item in legacy.ITEMS:
            self.assertFalse((self.old / item).exists(), item)
        self.assertEqual(legacy.migrate(self.new, self.old), [])  # nothing left: a second start does nothing

    def test_never_overwrites_a_new_one(self):
        self.fill_old()
        (self.new / 'api' / 'pdfium.wasm').write_bytes(b'new')
        done = dict(legacy.migrate(self.new, self.old))
        self.assertEqual(done['api/pdfium.wasm'], 'kept')
        self.assertEqual((self.new / 'api' / 'pdfium.wasm').read_bytes(), b'new')
        self.assertEqual((self.old / 'api' / 'pdfium.wasm').read_bytes(), b'\0asm')  # left as it was
        self.assertEqual(done['model-runtime'], 'moved')

    def test_nothing_without_an_old_folder(self):
        self.assertEqual(legacy.migrate(self.new, self.root / 'absent'), [])
        self.assertEqual(legacy.migrate(self.new, self.new), [])  # the same folder is never "old"
        self.assertEqual(legacy.migrate(self.new, self.old), [])  # an old folder with none of the items

    def test_a_failure_is_reported_not_raised(self):
        self.fill_old()

        def refuse(source, target):
            raise PermissionError('denied')
        done = dict(legacy.migrate(self.new, self.old, replace=refuse))
        self.assertTrue(done['api/pdfium.wasm'].startswith('PermissionError'))
        self.assertTrue((self.old / 'api' / 'pdfium.wasm').is_file())
        out = io.StringIO()
        legacy.report(list(done.items()), out)
        self.assertIn('could not move api/pdfium.wasm', out.getvalue())
        self.assertIn('install it again', out.getvalue())

    def test_a_link_is_not_followed(self):
        target = self.root / 'elsewhere'
        target.mkdir()
        try:
            (self.old / 'model-runtime').symlink_to(target, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest('no symbolic links here')
        self.assertEqual(legacy.migrate(self.new, self.old), [])
        self.assertFalse((self.new / 'model-runtime').exists())

    def test_a_package_is_left_alone(self):
        self.fill_old()
        with mock.patch('desmou.legacy.packaged', return_value=True):
            self.assertEqual(legacy.migrate(self.new, self.old), [])
        self.assertTrue((self.old / 'api' / 'pdfium.wasm').is_file())

    def test_report_is_quiet_when_nothing_moved(self):
        out = io.StringIO()
        legacy.report([('api/pdfium.wasm', 'kept')], out)
        self.assertEqual(out.getvalue(), '')
        legacy.report([('model-runtime', 'moved')], out)
        self.assertIn('moved model-runtime from desmou/ to desmou/', out.getvalue())

    def test_items_match_the_code_that_installs_them(self):
        from desmou import model_runtime
        from desmou.api import pdf_runtime, pdf_wasm_install
        pkg = legacy.PACKAGE
        self.assertEqual(pdf_runtime.BASE, pkg / 'api' / 'pdf-runtime')
        self.assertEqual(model_runtime.BASE, pkg / 'model-runtime')
        self.assertEqual(pdf_wasm_install.TARGET, pkg / 'api')
        ignored = (Path(__file__).resolve().parents[1] / '.gitignore').read_text(encoding='utf-8')
        for line in ('desmou/api/pdf-runtime/', 'desmou/model-runtime/', 'desmou/api/pdfium-notices/',
                     'desmou/api/pdf-runtime/', 'desmou/model-runtime/', 'desmou/api/pdfium-notices/', '*.wasm'):
            self.assertIn(line + '\n', ignored)

    def test_main_moves_before_the_launch(self):
        from desmou import __main__ as entry
        calls = []
        with mock.patch('desmou.legacy.migrate', side_effect=lambda: calls.append('migrate') or []), \
                mock.patch('desmou.api.launcher.launch', side_effect=lambda *a, **k: calls.append('launch') or 0):
            self.assertEqual(entry.main(['--browser']), 0)
        self.assertEqual(calls, ['migrate', 'launch'])


if __name__ == '__main__':
    unittest.main()
