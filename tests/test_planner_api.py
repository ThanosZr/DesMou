"""Actual SQLite API-service boundary with injected synthetic catalogue evidence."""
from pathlib import Path
import tempfile
import unittest

from desmou.api.planner import PlannerAPI
from desmou.library import RevisionConflict
from test_planner_projection import catalogue, Exam


def source(root):
    return ('fixture', catalogue(), [Exam()], {'exams': [{'exam_id': 'exam:1', 'observation_id': 'observation:1'}], 'artifacts': []})


class PlannerAPITests(unittest.TestCase):
    def test_select_edit_and_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'local'
            api = PlannerAPI(root, source)
            self.assertFalse(root.exists())
            req = {'action': 'select', 'kind': 'exam', 'id': 'observation:1', 'expected': None, 'snapshot': 'fixture'}
            with self.assertRaises(RevisionConflict):
                api.write({**req, 'snapshot': 'stale'})
            row = api.write(req)
            self.assertEqual(api.read()['schedule'][0]['source_status'], 'current')
            update = {'action': 'save', 'kind': 'exam', 'id': 'observation:1', 'expected': row['revision'],
                      'value': {'override_date': '2027-01-12', 'override_time': None}}
            api.write(update)
            with self.assertRaises(RevisionConflict):
                api.write(update)
            self.assertEqual(PlannerAPI(root, source).read()['schedule'][0]['date'], '2027-01-12')
            self.assertFalse((root / 'community').exists())

    def test_private_read_when_public_source_broken(self):
        def broken(root):
            raise OSError('fixture')
        with tempfile.TemporaryDirectory() as folder:
            api = PlannerAPI(folder, broken)
            api.write({'action': 'save', 'kind': 'note', 'id': 'note:1', 'expected': None,
                       'value': {'course_id': None, 'text': 'Synthetic note'}})
            result = api.read()
            self.assertTrue(result['source_error'])
            self.assertEqual(result['records']['note'][0]['value']['text'], 'Synthetic note')

    def test_reject_unknown_action_and_public_metadata_edit(self):
        with tempfile.TemporaryDirectory() as folder:
            api = PlannerAPI(folder, source)
            for data in [{'kind': 'course', 'action': 'save', 'id': 'course:1', 'expected': None, 'value': {}},
                         {'kind': 'note', 'action': 'save', 'id': 'note:1', 'expected': 'invalid', 'value': {}},
                         {'kind': 'note', 'action': 'publish', 'id': 'note:1', 'expected': None}]:
                with self.assertRaises(ValueError):
                    api.write(data)
