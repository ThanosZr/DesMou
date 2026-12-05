"""Track G (USER D320–D322, D323): the grade statistics' format, figures and small-group rule (desmou.core.gradestats)."""
import copy
import math
import statistics
import unittest

from desmou.core import gradestats as g


def exam(**over):
    e = {'year': 2025, 'period': 'regular', 'month': 2, 'scale': {'max': 10, 'pass': 5, 'step': 0.5},
         'histogram': [[0, 2], [3, 3], [4.5, 2], [5, 4], [6.5, 3], [8, 2], [10, 1]],
         'source': {'kind': 'official', 'url': 'https://www.ece.ntua.gr/stats/2025-02.csv', 'date': '2025-03-10', 'licence': 'CC-BY-4.0'}}
    e.update(over)
    return e


def course(*exams):
    return {'format': g.FORMAT, 'course': '3173', 'title': 'Σήματα και Συστήματα', 'exams': list(exams) or [exam()]}


class Figures(unittest.TestCase):
    def test_exact_figures_match_the_grades_themselves(self):
        e = exam()
        grades = [x for v, n in e['histogram'] for x in [v] * n]
        s = g.exam_stats(g.validate_exam(e))
        self.assertEqual((s['participants'], s['passed']), (17, 10))
        self.assertAlmostEqual(s['pass_rate'], 10 / 17)
        self.assertAlmostEqual(s['mean'], round(statistics.fmean(grades), 3))
        self.assertAlmostEqual(s['median'], statistics.median(grades))
        self.assertAlmostEqual(s['sd'], round(statistics.pstdev(grades), 3))  # the cohort's own σ
        self.assertTrue(s['exact'])
        self.assertEqual(s['histogram'], sorted(e['histogram']))
        even = exam(histogram=[[4, 5], [6, 5]])
        self.assertEqual(g.exam_stats(even)['median'], 5)  # two middle values: their mean

    def test_ranges_give_estimates_marked_so(self):
        e = exam(histogram=None)
        del e['histogram']
        e['bins'] = [[0, 2.5, 4], [2.5, 5, 6], [5, 7.5, 8], [7.5, 10, 2]]
        s = g.exam_stats(g.validate_exam(e))
        self.assertFalse(s['exact'])
        self.assertEqual((s['participants'], s['passed']), (20, 10))
        mids = [1.25] * 4 + [3.75] * 6 + [6.25] * 8 + [8.75] * 2
        self.assertAlmostEqual(s['mean'], round(statistics.fmean(mids), 3))
        self.assertAlmostEqual(s['median'], 5.0)  # the 10th of 20 falls at the end of the second range
        straddle = copy.deepcopy(e)
        straddle['bins'] = [[0, 6, 15], [6, 10, 5]]
        with self.assertRaises(ValueError):
            g.exam_stats(g.validate_exam(straddle))  # a range across the pass mark cannot say who passed

    def test_source_summary_makes_ranges_exact(self):
        e = exam(summary={'mean': 5.25, 'median': 5.5, 'sd': 2.4})
        s = g.exam_stats(g.validate_exam(e))
        self.assertEqual((s['mean'], s['median'], s['sd'], s['exact']), (5.25, 5.5, 2.4, True))

    def test_small_groups_are_never_shown(self):
        small = exam(histogram=[[4, 3], [7, 6]])  # 9 people
        self.assertTrue(g.exam_stats(small)['suppressed'])
        self.assertNotIn('histogram', {k for k, v in g.exam_stats(small).items() if v is not None})
        published = g.publishable(small)
        self.assertEqual(published['suppressed'], True)
        self.assertEqual(published['participants'], 9)
        self.assertNotIn('histogram', published)
        self.assertNotIn('scale', published)
        g.validate_exam(published)
        self.assertEqual(g.publishable(exam()), exam())  # 17 people: published as it is
        with self.assertRaises(ValueError):
            g.validate_exam({**published, 'participants': 12})  # a suppressed exam is a small one
        with self.assertRaises(ValueError):
            g.validate_exam({**published, 'histogram': [[5, 9]]})

    def test_course_order_newest_first(self):
        c = course(exam(year=2023, month=6), exam(year=2025, month=9, period='resit'), exam(year=2025, month=2))
        names = [(e['year'], e['month']) for e in g.course_stats(c)['exams']]
        self.assertEqual(names, [(2025, 9), (2025, 2), (2023, 6)])


class Validation(unittest.TestCase):
    def test_rejects(self):
        bad = []
        for key, value in [('period', 'winter'), ('year', 1980), ('month', 13), ('year', True)]:
            bad.append(exam(**{key: value}))
        bad.append(exam(histogram=[[5.25, 3]]))  # not on the scale's step
        bad.append(exam(histogram=[[11, 3]]))  # above the scale
        bad.append(exam(histogram=[[5, 3], [5, 2]]))  # the same grade twice
        bad.append(exam(histogram=[[5, -1]]))
        bad.append(exam(histogram=[[5, 3.0]]))
        bad.append(exam(histogram=[[float('nan'), 3]]))
        bad.append(exam(participants=99))  # differs from the counts
        bad.append(exam(source={'kind': 'scraped'}))
        bad.append(exam(source={'kind': 'official', 'url': 'http://insecure.example.org/x'}))
        bad.append(exam(source={'kind': 'official', 'date': '2025-13-01'}))
        bad.append(exam(name='a person'))  # nothing but the format's fields
        both = exam(); both['bins'] = [[0, 10, 17]]; bad.append(both)
        overlap = exam(); del overlap['histogram']; overlap['bins'] = [[0, 6, 3], [5, 10, 3]]; bad.append(overlap)
        for e in bad:
            with self.subTest(e=e), self.assertRaises(ValueError):
                g.validate_exam(e)
        for c in [{**course(), 'format': 'other'}, {**course(), 'course': '31x3'}, {**course(), 'extra': 1}, course(exam(), exam())]:
            with self.subTest(c=c), self.assertRaises(ValueError):
                g.validate(c)

    def test_course_number(self):
        self.assertEqual(g.course_number('ntua-ece:course:3173'), '3173')
        for bad in ('ntua-ece:course:31', 'other:course:3173', 3173, 'ntua-ece:course:3173/../x'):
            self.assertIsNone(g.course_number(bad))


if __name__ == '__main__':
    unittest.main()
