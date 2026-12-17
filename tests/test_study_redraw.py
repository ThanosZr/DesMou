"""Only closed, equally spaced and fully decoded redraw series enter a fit."""
import unittest

from tools.study_redraw import summarize


class StudyRedraw(unittest.TestCase):
    def series(self, stride=100):
        return [dict(cycle=i*stride, checks=8*i*stride+1, loads=8*i*stride+1,
                     draws=8*i*stride+1, clears=8*i*stride+1, urls=1,
                     processes={'browser': 1, 'renderer': 3, 'GPU': 1},
                     browser=42, renderer=5000 if not i else 300+5*i, GPU=900-10*i)
                for i in range(6)]

    def test_baseline_outside_fit_and_no_smoke_fit(self):
        report = summarize(self.series(), 100)
        self.assertEqual(report['renderer'], dict(initial_kib=5000, final_kib=325, kib_per_100=5))
        self.assertEqual(report['GPU']['kib_per_100'], -10)
        self.assertEqual(report['browser']['kib_per_100'], 0)
        self.assertNotIn('kib_per_100', summarize(self.series(1), 1)['renderer'])

    def test_incomplete_or_different_work_is_excluded(self):
        with self.assertRaises(ValueError):
            summarize(self.series()[:-1], 100)
        for key in ('cycle', 'loads', 'checks', 'draws', 'clears', 'urls', 'processes'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                rows = self.series()
                rows[3][key] = 0
                summarize(rows, 100)
