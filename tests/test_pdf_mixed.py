"""D566: exercise the real demo, its deadline, and the per-fixture observer."""
from contextlib import redirect_stdout
import io
import json
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from desmou.workers.scheduler import Scheduler, demo
from tools.e2e_wait import JobFailed, wait_job
from tools.pdf_mixed import chromium_rss, observe_mixed_job


class MixedPDF(unittest.TestCase):
    def setUp(self):
        self.scheduler = Scheduler({'demo': demo})
        self.addCleanup(self.scheduler.close)
        self.output = io.StringIO()

    def report(self):
        raw = self.output.getvalue()
        self.assertNotIn('PRIVATE', raw)
        self.assertIs(self.scheduler.handlers['demo'], demo)
        return json.loads(raw)['pdf_mixed_timing']

    def test_partial_drift_keeps_early_wake_and_largest_step(self):
        from tools.pdf_mixed import event_drift
        self.assertEqual(event_drift([.020]*3, [.042, .125, .001]), dict(
            by_step_ms=[22, 105, -19], over_20_ms=2, over_100_ms=1, worst_step=2, total_ms=108))
        self.assertIsNone(event_drift([], [])['worst_step'])
        with self.assertRaises(ValueError):
            event_drift([.020], [])

    def test_real_demo_and_unchanged_status(self):
        s = self.scheduler
        with redirect_stdout(self.output), observe_mixed_job(s) as probe:
            probe.key = s.submit('demo', 'foundation-demo', 1, {'steps': 80})
            probe.frames_start = probe.timer()
            result = wait_job(lambda: s.status(probe.key), 'real scheduler')
            # Stand in for the frame interval here, never claim a browser run.
            probe.frames_end = probe.timer()
            probe.frame_count = 12
        self.assertEqual(result['result'], {'steps': 80})
        self.assertEqual(result['progress'], 100)
        self.assertNotIn(probe.key, self.output.getvalue())
        report = self.report()
        self.assertEqual(report['state'], 'succeeded')
        self.assertEqual(report['whole_steps']['samples'], 80)
        self.assertEqual(report['event_waits']['samples'], 80)
        self.assertEqual(report['cancellation_checks']['samples'], 80)
        self.assertEqual(len(report['handler_to_every_20_ms']), 4)
        self.assertGreaterEqual(report['submit_to_handler_ms'], 0)
        self.assertGreater(report['overlap_ms'], 0)
        self.assertLessEqual(report['steps_during_frames'], 80)

    def test_control_without_frames_keeps_handler_and_no_identifier(self):
        from tools.pdf_mixed import without_frames
        report = without_frames(self.scheduler)
        self.assertIs(self.scheduler.handlers['demo'], demo)
        self.assertEqual(report['frames'], 0)
        self.assertEqual(report['budget_ms'], 10000)
        self.assertEqual(report['state'], 'succeeded')
        self.assertEqual(report['event_waits']['samples'], 80)
        self.assertNotIn('id', report)
        self.assertNotIn('overlap_ms', report)

    def test_real_scheduler_timeout_stays_a_failure(self):
        s = self.scheduler
        with self.assertRaisesRegex(JobFailed, 'timed_out'), redirect_stdout(self.output), observe_mixed_job(s) as probe:
            probe.key = s.submit('demo', 'foundation-demo', 1, {'steps': 80}, timeout=.075)
            wait_job(lambda: s.status(probe.key), 'real timeout')
        self.assertNotIn(probe.key, self.output.getvalue())
        report = self.report()
        self.assertEqual(report['budget_ms'], 75)
        self.assertEqual(report['state'], 'timed_out')
        if report['worker_sample']:
            self.assertLess(report['completed_steps'], 80)
            self.assertLessEqual(report['remaining_at_exit_ms'], 0)

    def run_model(self, *, interrupt=None, interval=(1.2, 1.8), frames=12, budget=10):
        # A controlled clock separates dispatch, wakeups and progress updates.
        t = [1.0]
        job = dict(id='PRIVATE_KEY', created=.5, deadline=.5+budget, resource='foundation-demo',
                   state='succeeded', snapshot='PRIVATE_SNAPSHOT')
        s = SimpleNamespace(handlers={'demo': demo}, jobs={job['id']: job}, cv=threading.Condition())
        self.model = s
        values = []

        def wait(seconds):
            self.assertEqual(seconds, .02)
            t[0] += .022
            if len(values) == 76 and interrupt == 'wait':
                job['state'] = 'timed_out'
                raise InterruptedError('PRIVATE_ERROR')

        def checkpoint(progress):
            if progress is None:
                t[0] += .001
                if len(values) == 76 and interrupt == 'check':
                    job['state'] = 'timed_out'
                    raise InterruptedError('PRIVATE_ERROR')
                return
            t[0] += .002
            if len(values) == 76 and interrupt == 'progress':
                job['state'] = 'cancelled'
                raise InterruptedError('PRIVATE_ERROR')
            values.append(progress)

        job['event'] = SimpleNamespace(wait=wait)
        ctx = SimpleNamespace(_job=job, checkpoint=checkpoint)
        with redirect_stdout(self.output), observe_mixed_job(s, clock=lambda: t[0], timer=lambda: t[0]+4000) as probe:
            probe.key = job['id']
            probe.frames_start, probe.frames_end = (x+4000 for x in interval)
            probe.frame_count = frames
            result = s.handlers['demo']({'steps': 80, 'extra': 'PRIVATE_INPUT'}, ctx)
        self.assertEqual(result, {'steps': 80})
        self.assertEqual(values, [i*100//80 for i in range(1, 81)])

    def test_queue_step_and_overlap_breakdown(self):
        self.run_model()
        report = self.report()
        self.assertIs(self.model.handlers['demo'], demo)
        self.assertEqual(report['submit_to_handler_ms'], 500)
        self.assertEqual(report['requested_ms'], 1600)
        self.assertEqual(report['waits']['total_ms'], 1840)
        self.assertEqual(report['event_waits']['total_ms'], 1760)
        self.assertEqual(report['event_drift'], dict(by_step_ms=[2]*80, over_20_ms=0, over_100_ms=0,
                                                     worst_step=1, total_ms=160))
        self.assertEqual(report['cancellation_checks']['total_ms'], 80)
        self.assertEqual(report['progress_updates']['total_ms'], 160)
        self.assertEqual(report['whole_steps']['p95_ms'], 25)
        self.assertEqual(report['handler_to_every_20_ms'], [500, 1000, 1500, 2000])
        self.assertEqual(report['remaining_at_exit_ms'], 7500)
        self.assertEqual(report['overlap_ms'], 600)

    def test_interrupted_cancellation_check_has_its_own_sample(self):
        with self.assertRaises(InterruptedError):
            self.run_model(interrupt='check')
        report = self.report()
        self.assertEqual(report['event_waits']['samples'], 77)
        self.assertEqual(report['cancellation_checks']['samples'], 77)
        self.assertEqual(report['progress_updates']['samples'], 76)
        self.assertEqual(report['completed_steps'], 76)
        self.assertEqual(report['interrupted'], 'wait')

    def test_interrupt_in_either_phase_is_not_swallowed(self):
        for phase in ('wait', 'progress'):
            self.output = io.StringIO()
            with self.subTest(phase=phase), self.assertRaisesRegex(InterruptedError, 'PRIVATE_ERROR'):
                self.run_model(interrupt=phase)
            report = self.report()
            self.assertIs(self.model.handlers['demo'], demo)
            self.assertEqual(report['completed_steps'], 76)
            self.assertEqual(report['waits']['samples'], 77)
            self.assertEqual(report['interrupted'], phase)

    def test_reject_serial_short_or_extended_scenario(self):
        for options in (dict(interval=(3.1, 3.5)), dict(frames=11), dict(budget=11)):
            self.output = io.StringIO()
            with self.subTest(options=options), self.assertRaisesRegex(AssertionError, 'mixed PDF'):
                self.run_model(**options)

    def test_no_submission_or_worker_never_masks_primary_error(self):
        with self.assertRaisesRegex(RuntimeError, 'PRIVATE'), redirect_stdout(self.output), observe_mixed_job(self.scheduler):
            raise RuntimeError('PRIVATE_ERROR')
        self.assertEqual(self.report(), {'frames': 0, 'state': 'unavailable'})

    def test_chromium_only_sampler(self):
        for name in ('webkit', 'firefox', 'chromium'):
            with self.subTest(engine=name), patch.dict('os.environ', DESMOU_E2E_ENGINE=name), \
                    patch('tools.pdf_mixed.BrowserRSS') as sampler:
                with chromium_rss() as rss:
                    if name == 'chromium':
                        sampler.assert_called_once_with()
                        self.assertIs(rss, sampler.return_value.__enter__.return_value)
                    else:
                        self.assertIsNone(rss)
                        sampler.assert_not_called()


if __name__ == '__main__':
    unittest.main()
