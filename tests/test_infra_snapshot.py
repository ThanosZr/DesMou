"""Only validated, immutable grade snapshots are reachable over HTTP."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from desmou.infra import store, server
from tests.test_infra import data_folder
from tools import school_demo


class Publication(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data, _ = data_folder(tmp.name)
        self.file = store.course_path(self.data, '3173')

    def test_read_only_snapshot_survives_disk_edit(self):
        raw = self.file.read_bytes()
        with patch.object(store, '_atomic', side_effect=PermissionError):
            service = server.make_server(self.data, port=0)
        self.addCleanup(service.server_close)
        self.file.write_bytes(raw + b' ')
        self.assertEqual(service.files['3173.json'], raw)
        with self.assertRaises(ValueError):
            store.snapshot(self.data)

    def test_mismatch_and_unpublished_course(self):
        value = json.loads(self.file.read_bytes())
        self.file.with_name('3141.json').write_bytes(store.dump(value))
        with self.assertRaises(ValueError):
            store.check(self.data)
        self.file.with_name('3141.json').unlink()
        value['exams'] = [dict(year=2025, period='regular', source={'kind': 'teacher'},
                               scale={'max': 10, 'pass': 5, 'step': 0.5}, histogram=[[6, 9]])]
        self.file.write_bytes(store.dump(value))
        with self.assertRaises(ValueError):
            store.check(self.data)

    def test_missing_and_invalid_index(self):
        index = self.data / 'grades/index.json'
        index.write_text('{"format": "wrong"}', encoding='utf-8')
        with self.assertRaises(ValueError):
            store.snapshot(self.data)
        index.unlink()
        with self.assertRaises(FileNotFoundError):
            store.snapshot(self.data)
        self.assertFalse(index.exists())

    def test_demo(self):
        with self.assertRaises(ValueError):
            school_demo.prepare(self.root)
        root = self.root / 'demo'
        school_demo.check(root, school_demo.prepare(root))
