"""The browser checks' wait on a backend job (tools/e2e_wait.py, USER D343 (A)): it waits on the state, ends at once on a state
that is an end, says what it waited for, and gives up with the last state; no browser, no sleep (a fake clock and a fake sleep)."""
import unittest

from tools.e2e_wait import (JOB_TIMEOUT, MODEL_TERMINAL, SCHEDULER_TERMINAL, JobFailed, JobTimeout, page_job, wait_job)


class Clock:
    """A clock that only the fake sleep moves, so a wait of minutes takes no time."""
    def __init__(self):
        self.now, self.slept = 0.0, []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds


def script(*states):
    """A `read` that answers the given jobs one by one and then keeps answering the last."""
    answers = list(states)
    calls = []

    def read():
        calls.append(1)
        return answers.pop(0) if len(answers) > 1 else answers[0]
    read.calls = calls
    return read


def job(state, **more):
    return {'state': state, **more}


class WaitJobTest(unittest.TestCase):
    def wait(self, read, what='the job', timeout=5, **options):
        clock = Clock()
        try:
            return wait_job(read, what, timeout, sleep=clock.sleep, clock=clock, **options), clock
        except (JobFailed, JobTimeout) as error:
            error.clock = clock
            raise

    def test_a_job_that_succeeds_is_returned_at_once(self):
        got, clock = self.wait(script(job('succeeded', progress=100)))
        self.assertEqual(got['state'], 'succeeded')
        self.assertEqual(clock.slept, [], 'no sleep before the first reading, none after the end')

    def test_states_that_are_not_an_end_are_waited_through(self):
        read = script(None, job('queued'), job('running', progress=10), job('running', progress=60), job('cancelling'), job('succeeded'))
        got, clock = self.wait(read)
        self.assertEqual(got['state'], 'succeeded')
        self.assertEqual(len(read.calls), 6)
        self.assertEqual(len(clock.slept), 5)

    def test_cancelling_is_a_step_not_an_end(self):
        # The state the macOS runner showed in D342: the check must not stop here.
        got, _ = self.wait(script(job('running'), job('cancelling'), job('cancelling'), job('succeeded')))
        self.assertEqual(got['state'], 'succeeded')

    def test_a_failed_job_fails_at_once_with_its_error(self):
        read = script(job('running'), job('failed', error='runtime:OSError', step='model'))
        with self.assertRaises(JobFailed) as caught:
            self.wait(read, what='the image to LaTeX job')
        message = str(caught.exception)
        for part in ('the image to LaTeX job', "state 'failed'", 'step model', 'error runtime:OSError', 'running → failed'):
            self.assertIn(part, message)
        self.assertEqual(len(read.calls), 2, 'it did not read again after the end')

    def test_cancelled_timed_out_and_stale_are_failures_not_waits(self):
        for state in ('cancelled', 'timed_out', 'stale'):
            with self.subTest(state=state), self.assertRaises(JobFailed) as caught:
                self.wait(script(job('running'), job(state)))
            self.assertIn("state '%s'" % state, str(caught.exception))

    def test_a_job_that_never_ends_fails_with_its_last_state(self):
        with self.assertRaises(JobTimeout) as caught:
            self.wait(script(job('queued'), job('running', progress=40)), what='the mixed workload job', timeout=3)
        message = str(caught.exception)
        for part in ('the mixed workload job', '3 s', "state 'running'", 'progress 40%', 'queued → running'):
            self.assertIn(part, message)
        self.assertGreaterEqual(caught.exception.clock.now, 3)
        self.assertLess(caught.exception.clock.now, 3.2, 'the last sleep was cut to the bound, never past it')

    def test_a_job_that_never_appears_says_so(self):
        with self.assertRaises(JobTimeout) as caught:
            self.wait(script(None), timeout=1)
        self.assertIn('no job state yet', str(caught.exception))
        self.assertIn('states seen: none', str(caught.exception))

    def test_the_timeout_is_a_parameter_with_a_default_per_kind(self):
        for kind, bound in JOB_TIMEOUT.items():
            with self.subTest(kind=kind), self.assertRaises(JobTimeout) as caught:
                self.wait(script(job('running')), timeout=None, kind=kind)
            self.assertIn('%g s' % bound, str(caught.exception))
            self.assertAlmostEqual(caught.exception.clock.now, bound, delta=0.1)
        self.assertGreater(JOB_TIMEOUT['model'], JOB_TIMEOUT['scheduler'], 'an OCR job takes far longer than a scheduler job')
        with self.assertRaises(JobTimeout) as caught:  # an explicit bound wins over the kind's
            self.wait(script(job('running')), timeout=2, kind='model')
        self.assertAlmostEqual(caught.exception.clock.now, 2, delta=0.1)

    def test_a_model_job_ends_in_its_own_states(self):
        self.assertNotIn('timed_out', MODEL_TERMINAL)
        self.assertIn('timed_out', SCHEDULER_TERMINAL)
        got, _ = self.wait(script(job('running', step='runtime'), job('running', step='model'), job('succeeded', progress=100)), kind='model')
        self.assertEqual(got['progress'], 100)
        with self.assertRaises(JobFailed):
            self.wait(script(job('running'), job('failed', error='OSError')), kind='model')
        # `timed_out` is no end of a model's job: a model job in that state (it cannot be) would be waited on, not failed.
        with self.assertRaises(JobTimeout):
            self.wait(script(job('timed_out')), kind='model', timeout=1)

    def test_a_check_may_expect_another_end(self):
        # A check that cancels a job on purpose waits for `cancelled`, and a `succeeded` then is the surprise.
        got, _ = self.wait(script(job('running'), job('cancelling'), job('cancelled')), ok={'cancelled'})
        self.assertEqual(got['state'], 'cancelled')
        with self.assertRaises(JobFailed):
            self.wait(script(job('succeeded')), ok={'cancelled'})

    def test_bad_arguments_are_refused(self):
        clock = Clock()
        for arguments in ({'timeout': 0}, {'timeout': -1}, {'timeout': None, 'kind': 'nothing'}, {'ok': {'running'}}):
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                wait_job(script(job('running')), 'x', **{'sleep': clock.sleep, 'clock': clock, 'timeout': 1, **arguments})

    def test_a_reading_that_is_not_a_job_is_described_not_crashed_on(self):
        with self.assertRaises(JobTimeout) as caught:
            self.wait(script('boom'), timeout=1)
        self.assertIn("'boom'", str(caught.exception))


class PageJobTest(unittest.TestCase):
    """page_job reads through the page: the scheduler's job as it is, a model's as the `job` of the model's state."""

    class Page:
        def __init__(self, *answers):
            self.answers, self.paths, self.waited = list(answers), [], []

        def evaluate(self, expression, path):
            self.paths.append(path)
            return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]

        def wait_for_timeout(self, ms):
            self.waited.append(ms)

    def test_the_schedulers_job(self):
        page = self.Page(job('queued'), job('running'), job('succeeded'))
        self.assertEqual(page_job(page, '/api/jobs/abc', 'a job')['state'], 'succeeded')
        self.assertEqual(page.paths, ['/api/jobs/abc'] * 3)
        self.assertEqual(page.waited, [50, 50])

    def test_a_models_job_is_the_job_field(self):
        page = self.Page({'installed': False, 'job': None}, {'job': job('running', step='runtime')}, {'job': job('succeeded')})
        self.assertEqual(page_job(page, '/api/ocr-model', 'the model install', kind='model')['state'], 'succeeded')

    def test_a_failure_through_the_page(self):
        page = self.Page(job('running'), job('timed_out'))
        with self.assertRaises(JobFailed):
            page_job(page, '/api/jobs/abc', 'a job')


class RouteTransitions(unittest.TestCase):
    def test_route_bounds_apply_to_dom_events_even_when_the_poll_was_delayed(self):
        from tools.ocean_drive_e2e import check_route_time
        label = 'route 3 -> miami'
        check_route_time(dict(enabledMs=85000, hudMs=98000, ms=155000), label)
        for enabled, hud, now, phase in [(None, None, 90000, 'selector'), (91000, 92000, 93000, 'selector'),
                                         (4100, None, 49100, 'first position'), (5000, 51000, 52000, 'first position')]:
            with self.assertRaisesRegex(TimeoutError, label + ' ' + phase):
                check_route_time(dict(enabledMs=enabled, hudMs=hud, ms=now), label)

    def test_require_the_new_canvas_and_first_position_for_this_route(self):
        from tools.ocean_drive_e2e import route_stage
        ready = dict(route='miami', enabled=True, hudVisible=True, canvases=1, replaced=True,
                     maximum=125, enabledMs=13700, hudMs=16000)
        for key, value, expected in (
                ('route', 'ibiza', 'wrong selection'), ('enabled', False, 'mount pending'),
                ('replaced', False, 'mount failed'), ('canvases', 2, 'mount failed'),
                ('hudVisible', False, 'mount failed'), ('hudMs', None, 'first position pending'),
                ('maximum', 638, 'wrong maximum'), ('maximum', 125, 'ready')):
            self.assertEqual(route_stage(dict(ready, **{key: value}), 'miami'), expected)
        for maximum, expected in ((125, 'wrong maximum'), (600, 'wrong maximum'), (638, 'ready')):
            self.assertEqual(route_stage(dict(ready, route='ibiza', maximum=maximum), 'ibiza'), expected)


if __name__ == '__main__':
    unittest.main()
