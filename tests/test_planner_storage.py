"""Real SQLite planner integration with synthetic input only."""
import tempfile
import unittest
from pathlib import Path

from desmou.library import Library, RevisionConflict
from desmou.library.planner import Planner, schedule
from test_planner_projection import catalogue, Exam


class PlannerStorageTests(unittest.TestCase):
    def test_private_selections_and_revision_conflict(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'local'
            lib = Library(root)
            planner = Planner(lib)
            cid = 'ntua-ece:course:0001'
            course = planner.select_course(catalogue(), cid, True, None)
            exam = planner.select_exam(catalogue(), [Exam()], 'observation:1', True, None)
            updated = planner.save('exam', exam.entity_id,
                                   {'override_date': '2027-01-12', 'override_time': '09:00'}, exam.revision)
            with self.assertRaises(RevisionConflict):
                planner.save('exam', exam.entity_id, {'override_date': None, 'override_time': None}, exam.revision)
            reopened = Library(root)
            self.assertEqual(schedule(reopened.list('exam'))[0]['date'], '2027-01-12')
            self.assertEqual(reopened.get('course', cid).revision, course.revision)
            with self.assertRaises(ValueError):
                Planner(reopened).save('exam', exam.entity_id, {'date': '2027-01-15'}, updated.revision)
            Planner(reopened).unselect('exam', exam.entity_id, updated.revision)
            self.assertEqual(schedule(Library(root).list('exam')), [])
            self.assertFalse((root / 'cache').exists())
            self.assertFalse((root / 'community').exists())

    def test_private_records_and_favorite_links_survive_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'local'
            lib = Library(root)
            planner = Planner(lib)
            values = {'plan': {'title': 'Synthetic plan', 'date_from': '2027-01-01', 'date_to': '2027-01-12'},
                      'task': {'title': 'Synthetic task', 'course_id': None, 'date': None, 'priority': 2, 'done': False},
                      'note': {'course_id': None, 'text': 'Synthetic note'},
                      'progress': {'course_id': None, 'subject_kind': 'topic', 'subject_id': 'topic:1', 'sources': [], 'percent': 40, 'topic_ids': []},
                      'collection': {'name': 'Synthetic collection'}, 'tag': {'name': 'Synthetic tag'},
                      'favorite': {'item_kind': 'document', 'item_id': 'doc:1', 'sources': [], 'pinned_revision': None,
                                   'label': 'Synthetic favorite', 'collection_ids': ['collection:1'], 'tag_ids': ['tag:1']}}
            for kind, value in values.items():
                planner.save(kind, kind + ':1', value, None)
            reopened = Library(root)
            for kind, value in values.items():
                self.assertEqual(reopened.get(kind, kind + ':1').value, value)
            self.assertEqual(len(reopened.favorites(collection='collection:1', tag='tag:1')), 1)


if __name__ == '__main__':
    unittest.main()
