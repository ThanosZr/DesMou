"""D352/D566: phase timings for the synthetic PDF acceptance workload only."""
from contextlib import contextmanager, nullcontext
import json
import time

from desmou.workers.scheduler import JobContext, TERMINAL
from tools.docking_e2e import BrowserRSS, distribution
from tools.e2e_engine import chromium


def chromium_rss():
    # The sampler enumerates Chromium descendants only. In WebKit its ps
    # subprocesses added work throughout rendering and reported a false zero.
    return BrowserRSS() if chromium() else nullcontext(None)


def _ms(seconds):
    return round(seconds * 1000, 3)


def _summary(durations):
    if not durations:
        return {'samples': 0, 'total_ms': 0}
    return {**distribution([v * 1000 for v in durations]), 'total_ms': _ms(sum(durations))}


def event_drift(requested, actual):
    # Compare each completed wait with its own request. Keep early wakes signed
    # (including cancellation). Never divide a partial run by the planned 80.
    deltas = [_ms(observed - target) for target, observed in zip(requested, actual, strict=True)]
    return dict(by_step_ms=deltas, over_20_ms=sum(d > 20 for d in deltas),
                over_100_ms=sum(d > 100 for d in deltas),
                worst_step=1 + deltas.index(max(deltas)) if deltas else None,
                total_ms=_ms(sum(actual) - sum(requested)))


class _TimedEvent:
    def __init__(self, event, clock):
        self.event, self.clock = event, clock
        self.durations = []

    def wait(self, seconds):
        start = self.clock()
        try:
            return self.event.wait(seconds)
        finally:
            self.durations.append(self.clock() - start)


class _MeasuredWait(JobContext):
    """Run the inherited wait against the original event and checkpoint.

    Only this worker sees the wrappers. The scheduler still owns its real
    event and job, including when another thread signals a cancellation.
    """
    def __init__(self, ctx, clock):
        self.ctx, self.clock = ctx, clock
        self.event = _TimedEvent(ctx._job['event'], clock)
        self._job = {'event': self.event}
        self.checks = []

    def checkpoint(self, progress=None):
        start = self.clock()
        try:
            return self.ctx.checkpoint(progress)
        finally:
            self.checks.append(self.clock() - start)


class _Steps:
    """Forward both demo calls unchanged. ctx.wait includes a cancellation check."""

    def __init__(self, ctx, clock):
        self.ctx = ctx
        self.clock = clock
        self.waits = []
        self.measured = _MeasuredWait(ctx, clock)
        self.updates = []
        self.completed = []
        self.step_durations = []
        self.requested = []
        self.interrupted = None

    def wait(self, seconds):
        self.requested.append(seconds)
        start = self.clock()
        self.step_start = start
        self.interrupted = 'wait'
        try:
            self.measured.wait(seconds)
            self.interrupted = None
        finally:
            self.waits.append(self.clock() - start)

    def checkpoint(self, progress=None):
        start = self.clock()
        self.interrupted = 'progress'
        try:
            self.ctx.checkpoint(progress)
            self.interrupted = None
        finally:
            end = self.clock()
            self.updates.append(end - start)
            if self.interrupted is None:
                self.completed.append(end)
                self.step_durations.append(end - self.step_start)


class MixedTiming:
    """One disposable server, one demo. Never serialize job IDs, payloads or exceptions."""

    def __init__(self, clock, timer, resource='foundation-demo'):
        self.resource = resource
        # Admission/deadline use the scheduler's monotonic clock. For the
        # shorter intervals use a separate, high-resolution timebase (on
        # Python 3.12 Windows, monotonic ticks only every 15.625 ms).
        self.clock = clock
        self.timer = timer
        self.key = None
        self.worker = None
        self.frames_start = self.frames_end = None
        self.frame_count = 0

    def measure(self, original, payload, ctx):
        # Observe the real scheduler's admission and deadline, including queue
        # delay and dispatch. No synthetic sleep or change to the job itself.
        job = ctx._job
        if not isinstance(payload, dict) or payload.get('steps') != 80 or job['resource'] != self.resource:
            return original(payload, ctx)
        entered = self.clock()
        steps = _Steps(ctx, self.timer)
        start = self.timer()
        try:
            return original(payload, steps)
        finally:
            stop = self.timer()
            self.worker = (job['id'], entered, self.clock(), steps, start, stop)

    def report(self, scheduler):
        report = {'frames': self.frame_count}
        with scheduler.cv:
            job = scheduler.jobs.get(self.key)
            if job is None:
                return {**report, 'state': 'unavailable'}
            created, deadline, state = job['created'], job['deadline'], job['state']
            worker = self.worker
        report.update(state=state, budget_ms=_ms(deadline-created),
                      observed_ms=_ms(self.clock()-created))
        if worker is None or worker[0] != self.key:
            return {**report, 'worker_sample': False}
        _, entered, ended, steps, start, stop = worker
        report.update(worker_sample=True, submit_to_handler_ms=_ms(entered-created),
                      handler_ms=_ms(stop-start), submit_to_exit_ms=_ms(ended-created),
                      remaining_at_exit_ms=_ms(deadline-ended), requested_ms=_ms(sum(steps.requested)),
                      waits=_summary(steps.waits), event_waits=_summary(steps.measured.event.durations),
                      event_drift=event_drift(steps.requested, steps.measured.event.durations),
                      cancellation_checks=_summary(steps.measured.checks),
                      progress_updates=_summary(steps.updates),
                      whole_steps=_summary(steps.step_durations),
                      completed_steps=len(steps.completed), interrupted=steps.interrupted,
                      handler_to_every_20_ms=[_ms(t-start) for t in steps.completed[19::20]])
        if self.frames_start is not None and self.frames_end is not None:
            first, last = self.frames_start, self.frames_end
            report.update(frame_loop_ms=_ms(last-first),
                          overlap_ms=_ms(max(0, min(stop, last)-max(start, first))),
                          steps_during_frames=sum(first <= t <= last for t in steps.completed))
        return report


def without_frames(scheduler):
    """Diagnostic only, after the terminal mixed sample on the same runner."""
    probe = MixedTiming(time.monotonic, time.perf_counter, 'pdf-idle-control')
    with scheduler.cv:
        original = scheduler.handlers['demo']
        scheduler.handlers['demo'] = lambda payload, ctx: probe.measure(original, payload, ctx)
    try:
        probe.key = scheduler.submit('demo', probe.resource, 1, {'steps': 80}, timeout=10)
        with scheduler.cv:
            ended = scheduler.cv.wait_for(
                lambda: scheduler.jobs[probe.key]['state'] in TERMINAL, timeout=12)
        if not ended:
            scheduler.cancel(probe.key)
            return {'state': 'unavailable'}
        return probe.report(scheduler)
    finally:
        with scheduler.cv:
            scheduler.handlers['demo'] = original


@contextmanager
def observe_mixed_job(scheduler, *, clock=time.monotonic, timer=time.perf_counter, control=False):
    """Instrument only this fixture's registered demo. Always restore it and emit on failure."""
    probe = MixedTiming(clock, timer)
    with scheduler.cv:
        original = scheduler.handlers['demo']
        scheduler.handlers['demo'] = lambda payload, ctx: probe.measure(original, payload, ctx)
    try:
        yield probe
    finally:
        with scheduler.cv:
            scheduler.handlers['demo'] = original
        report = probe.report(scheduler)
        print(json.dumps({'pdf_mixed_timing': report}), flush=True)
        if control and report['state'] in TERMINAL and probe.frame_count == 12:
            try:
                baseline = without_frames(scheduler)
            except Exception:
                baseline = {'state': 'unavailable'}
            print(json.dumps({'pdf_without_frames': baseline}), flush=True)
    # Run these checks only after the existing poll succeeded. Never replace
    # a failed frame or a terminal scheduler error with a secondary assertion.
    if not (report['state'] == 'succeeded' and report['frames'] == 12
            and report['budget_ms'] == 10000 and report.get('worker_sample')
            and report['completed_steps'] == 80
            and report['event_waits']['samples'] == report['cancellation_checks']['samples'] == 80
            and report['waits']['samples'] == 80 and report['requested_ms'] == 1600
            and report['progress_updates']['samples'] == 80 and report.get('overlap_ms', 0) > 0):
        raise AssertionError('incomplete or non-concurrent mixed PDF workload')
