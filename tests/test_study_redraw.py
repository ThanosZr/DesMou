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

    def test_idle_must_preserve_work_and_stay_out_of_fit(self):
        from tools.study_redraw import idle_changes
        rows = self.series()
        rows[-1].update(observed=4001, intercepted=0, wire=4001, bodies=4001, ok=1,
                        textErrors=4000, textRequests=1, hasText=True)
        idle = dict(rows[-1], idleMs=30100, renderer=250, GPU=870)
        self.assertEqual(idle_changes(rows, idle, 30000), dict(browser=0, renderer=-75, GPU=20))
        for key in ('idleMs', 'observed', 'processes', 'bodies', 'loads', 'textErrors'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                idle_changes(rows, dict(idle, **{key: 0}), 30000)

    def test_disposal_requires_same_work_and_released_view(self):
        from tools.study_redraw import disposal_changes
        idle = dict(self.series()[-1], wire=4001, bodies=4001, observed=4001, intercepted=0,
                    textErrors=4000, textRequests=1, ok=1, idleMs=30005)
        end = dict(idle, mounted=False, urls=0, renderer=300, GPU=890)
        self.assertEqual(disposal_changes(idle, end, 30000), dict(browser=0, renderer=-25, GPU=40))
        for key in ('idleMs', 'mounted', 'urls', 'observed', 'processes', 'loads', 'wire', 'bodies'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                disposal_changes(idle, dict(end, **{key: 1}), 30000)

    def test_second_idle_must_keep_the_same_live_view(self):
        from tools.study_redraw import held_changes
        idle = dict(self.series()[-1], wire=4001, bodies=4001, observed=4001, intercepted=0,
                    textErrors=4000, textRequests=1, ok=1, idleMs=30005, mounted=True, hasText=True)
        end = dict(idle, renderer=320, GPU=890)
        self.assertEqual(held_changes(idle, end, 30000), dict(browser=0, renderer=-5, GPU=40))
        for key in ('idleMs', 'mounted', 'urls', 'observed', 'hasText', 'clears', 'processes', 'bodies'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                held_changes(idle, dict(end, **{key: 0}), 30000)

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

    def test_successful_text_controls_require_exact_work(self):
        for arm in ('reuse', 'replay', 'consume', 'headers'):
            rows = self.series()
            for row in rows:
                n = row['checks']
                row.update(textRequests=1, textErrors=0, hasText=True, ok=1 if arm == 'reuse' else n,
                           wire=n if arm in ('consume', 'headers') else 1,
                           bodies=n if arm in ('consume', 'replay') else 1)
            summarize(rows, 100, arm)
            for key in ('textRequests', 'textErrors', 'ok', 'hasText', 'wire', 'bodies'):
                with self.subTest(arm=arm, key=key), self.assertRaises(ValueError):
                    bad = [dict(r) for r in rows]
                    bad[2][key] = not bad[2][key]
                    summarize(bad, 100, arm)

    def test_matched_route_controls_count_wire_calls_and_reject_late_samples(self):
        for routing in ('direct', 'routed'):
            rows = self.series()
            for row in rows:
                n = row['checks']
                row.update(textRequests=1, textErrors=0, wire=n, ok=n, bodies=1, hasText=True,
                           routing=routing, observed=n, intercepted=n if routing == 'routed' else 0,
                           blockMs=24000, missedBlocks=0)
            summarize(rows, 100, 'headers', routing)
            for key in ('routing', 'observed', 'intercepted', 'blockMs', 'missedBlocks'):
                with self.subTest(key=key, routing=routing), self.assertRaises(ValueError):
                    broken = [dict(r) for r in rows]
                    broken[2][key] = 'other' if key == 'routing' else -1
                    summarize(broken, 100, 'headers', routing)

    def test_404_only_after_success_and_same_wire_work(self):
        for arm in ('headers404', 'consume404'):
            rows = self.series()
            for row in rows:
                n = row['checks']
                row.update(textRequests=1, textErrors=n-1, ok=1, hasText=True, wire=n,
                           bodies=n if arm == 'consume404' else 1, routing='direct',
                           observed=n, intercepted=0, blockMs=24000, missedBlocks=0)
            summarize(rows, 100, arm, 'direct')
            for key in ('textRequests', 'textErrors', 'ok', 'wire', 'bodies', 'observed'):
                with self.subTest(key=key, arm=arm), self.assertRaises(ValueError):
                    broken = [dict(r) for r in rows]
                    broken[3][key] += 1
                    summarize(broken, 100, arm, 'direct')
