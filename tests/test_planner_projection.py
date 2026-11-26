"""Pure planner projection regressions; all data below are synthetic."""
from dataclasses import dataclass
from types import SimpleNamespace as Obj
import unittest

from desmou.library.planner import course_value, exam_value, recommendations, schedule


@dataclass(frozen=True, order=True)
class Source:
    kind: str = 'synthetic'
    url: str = 'https://example.invalid/course'
    revision: str = 'fixture'
    locator: str = 'row:1'
    year: str = ''


class Exam:
    course_key = 'synthetic'
    observation_id = 'observation:1'
    date = '2027-01-10'
    time = None
    timezone = 'Europe/Athens'
    source = Source()

    def identity(self, catalogue):
        return 'exam:1'


def catalogue():
    return Obj(courses={'ntua-ece:course:0001': [Obj(title='Synthetic course', source=Source())]},
               resolve=lambda kind, key: 'ntua-ece:course:0001')


def exam_record(ident, family, day, time=None, **changes):
    return Obj(entity_id=ident, value={'course_id': 'course:1', 'observation_id': ident,
               'exam_id': family, 'date': day, 'time': time, 'timezone': 'Europe/Athens',
               'sources': [], 'selected': True, 'override_date': None, 'override_time': None, **changes})


class PlannerProjectionTests(unittest.TestCase):
    def test_course_uses_source_and_stable_id(self):
        value = course_value(catalogue(), 'ntua-ece:course:0001')
        self.assertEqual(value['sources'][0]['locator'], 'row:1')
        self.assertEqual(value['identity_status'], 'canonical_reference')
        self.assertTrue(value['selected'])

    def test_unknown_course_rejected(self):
        with self.assertRaises(ValueError):
            course_value(catalogue(), 'unknown')

    def test_exam_preserves_unknown_time_and_overrides(self):
        v = exam_value(catalogue(), [Exam()], 'observation:1')
        self.assertIsNone(v['time'])
        v['override_time'] = '09:00'
        self.assertEqual(exam_value(catalogue(), [Exam()], 'observation:1', v)['override_time'], '09:00')

    def test_exam_identity_change_and_duplicates_rejected(self):
        v = exam_value(catalogue(), [Exam()], 'observation:1')
        v['exam_id'] = 'exam:other'
        for rows, previous in [([Exam()], v), ([Exam(), Exam()], None), ([], None)]:
            with self.assertRaises(ValueError):
                exam_value(catalogue(), rows, 'observation:1', previous)

    def test_schedule_conflicts_and_unknown(self):
        rows = [exam_record('a', 'e1', '2027-01-10'), exam_record('b', 'e2', '2027-01-10'),
                exam_record('c', 'e3', '2027-01-11'), exam_record('d', 'e4', None)]
        items = schedule(rows)
        self.assertEqual([r['id'] for r in items], ['a', 'b', 'c', 'd'])
        self.assertTrue(items[0]['same_day'] and items[0]['consecutive_day'])
        self.assertFalse(items[2]['same_day'])
        self.assertTrue(items[2]['consecutive_day'])
        self.assertIsNone(items[3]['date'])

    def test_duplicate_observations_not_distinct_exams(self):
        items = schedule([exam_record('a', 'e1', '2027-01-10'), exam_record('b', 'e1', '2027-01-10')])
        self.assertFalse(any(r['same_day'] for r in items))

    def test_source_changes_never_overwrite_override(self):
        record = exam_record('a', 'e1', '2027-01-10', override_date='2027-01-12')
        for obs, expected in [([], 'not_in_current_snapshot'), ([{'exam_id': 'e1', 'observation_id': 'b'}], 'changed'),
                              ([{'exam_id': 'e1', 'observation_id': 'a'}], 'current')]:
            item = schedule([record], obs)[0]
            self.assertEqual((item['date'], item['source_status']), ('2027-01-12', expected))
            self.assertEqual(record.value['date'], '2027-01-10')

    def test_recommendations_only_actual_selected_course_artifacts(self):
        courses = [Obj(entity_id='c1', value={'selected': True}), Obj(entity_id='c2', value={'selected': False})]
        items = [dict(course_id=cid, path=path, blob='fixture', year=year, period='winter', source={})
                 for cid, path, year in [('c1', 'b', 2024), ('c2', 'a', 2026), ('c1', 'a', 2025)]]
        result = recommendations(courses, items)
        self.assertEqual([r['path'] for r in result], ['a', 'b'])
        self.assertTrue(all(r['rating'] is None for r in result))
        self.assertEqual(recommendations(courses, []), [])
        self.assertEqual(len(recommendations(courses, items, 1)), 1)


if __name__ == '__main__':
    unittest.main()
