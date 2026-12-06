"""Waiting for a condition in a DesMou page from the browser checks (D130).

DesMou's pages have a strict Content-Security-Policy (`script-src 'self'`, no 'unsafe-eval').
Playwright 1.51 (the version the CI installs) evaluates a `wait_for_function` predicate
with `eval` inside the page: the first check runs inside the DevTools call, where Chrome
allows it, but every later check runs from `requestAnimationFrame`, where the page's CSP
refuses it ("Refused to evaluate a string as JavaScript because 'unsafe-eval' …"). A
condition that was not already true at the first check therefore failed in CI and passed
with the newer local Playwright. `wait_js` asks the page again from Python instead: each
check is its own `page.evaluate` (a DevTools call, no eval by the page), on every version.
"""
import time

POLL_MS = 50

# ---------------------------------------------------------------- waiting for a backend job (USER D343 (A))
# The states a job can end in, as the backend names them. The scheduler (desmou/workers/scheduler.py, TERMINAL) ends a job
# as succeeded, failed, cancelled, timed_out (its own deadline, 10 s unless the route says otherwise) or stale (a newer revision
# was admitted); `cancelling` is a step on the way to one of them, never an end. A model's job (desmou/ocr_model.py: the
# runtime's and the model's install, and the image-to-LaTeX work that will follow) has succeeded, failed (with an `error`) and
# cancelled. The two sets are different on purpose: a state outside the set a caller passes is a state to wait through.
SCHEDULER_TERMINAL = frozenset({'succeeded', 'failed', 'cancelled', 'timed_out', 'stale'})
MODEL_TERMINAL = frozenset({'succeeded', 'failed', 'cancelled'})
SUCCEEDED = frozenset({'succeeded'})
# How long a kind of job may take before the check gives up, in seconds. These are defaults for `wait_job(kind=...)`, not
# limits of the poller: every call can state its own `timeout`. A raster job or a scheduler demo ends in seconds; an OCR job
# (a model read and run on a CPU) takes minutes, so it has its own default, and a test of it should still say what it expects.
JOB_TIMEOUT = {'scheduler': 30.0, 'raster': 60.0, 'model': 900.0}


class JobFailed(AssertionError):
    """The job reached an end that is not the success the check wanted (failed, cancelled, timed out, stale)."""


class JobTimeout(TimeoutError):
    """The job was still going when the check's own bound ran out: a job that never ends fails, with its last state."""


def _describe(job):
    """One line on what the backend said of a job: its state and, when it gave them, step, progress, reason and error."""
    if not isinstance(job, dict):
        return 'no job state yet' if job is None else repr(job)[:120]
    bits = ["state '%s'" % job.get('state')]
    for key in ('step', 'progress', 'reason'):
        if job.get(key) not in (None, ''):
            bits.append('%s %s' % (key, job[key] if key != 'progress' else '%s%%' % job[key]))
    if job.get('error'):
        bits.append('error %s' % str(job['error'])[:200])
    return ', '.join(bits)


def wait_job(read, what, timeout=None, *, kind='scheduler', terminal=None, ok=SUCCEEDED, interval=POLL_MS / 1000,
             sleep=time.sleep, clock=time.monotonic):
    """Poll a backend job until it reaches an end and return its last state (a dict with the `state`).

    `read()` gives the job as the backend does (a dict with `state`, and when it has them `step`, `progress`, `error`), or
    None while the job is not there yet. `what` says in words what is waited for; it opens every failure message.
    The wait is on the state, never on a sleep that is made longer:
      * a state in `ok` (default: succeeded) ends it at once, returning the job;
      * any other end (`terminal` minus `ok`: failed, cancelled, timed_out, stale) raises JobFailed at once, with the state,
        the error the backend gave, how long the job had run and the states seen on the way;
      * a state that is not an end (queued, running, cancelling) is waited through;
      * `timeout` seconds (default: JOB_TIMEOUT[kind]; `kind` names the sort of job: 'scheduler', 'raster', 'model') of a job that
        has not ended raise JobTimeout that says what was waited for, in which state the job still was, and the states seen.
    `terminal` defaults to the scheduler's ends (SCHEDULER_TERMINAL) for kind 'scheduler' and 'raster' and to a model job's
    (MODEL_TERMINAL) for 'model'. `sleep` and `clock` are replaceable so that a test can run without waiting."""
    if timeout is None:
        if kind not in JOB_TIMEOUT:
            raise ValueError('unknown kind of job %r (known: %s)' % (kind, ', '.join(sorted(JOB_TIMEOUT))))
        timeout = JOB_TIMEOUT[kind]
    if not timeout > 0:
        raise ValueError('timeout must be positive, got %r' % (timeout,))
    if terminal is None:
        terminal = MODEL_TERMINAL if kind == 'model' else SCHEDULER_TERMINAL
    terminal, ok = frozenset(terminal), frozenset(ok)
    if not ok <= terminal:
        raise ValueError('the states that count as success must be ends: %s' % ', '.join(sorted(ok - terminal)))
    start = clock()
    trail, job = [], None
    while True:
        job = read()
        state = job.get('state') if isinstance(job, dict) else None
        if state is not None and (not trail or trail[-1] != state):
            trail.append(state)
        seen = ' → '.join(trail) or 'none'
        elapsed = clock() - start
        if state in ok:
            return job
        if state in terminal:
            raise JobFailed('%s: the job ended %s after %.1f s (states seen: %s)' % (what, _describe(job), elapsed, seen))
        if elapsed >= timeout:
            raise JobTimeout('%s: still not finished after %g s of waiting (a %s job; %s; states seen: %s)'
                             % (what, timeout, kind, _describe(job), seen))
        sleep(min(interval, max(0.0, timeout - elapsed)))


def page_job(page, path, what, timeout=None, **options):
    """`wait_job` on a job that DesMou's page reads from `path` (`/api/jobs/<id>` for the scheduler's jobs, `/api/ocr-model`
    for the models', whose job is the `job` field of the answer): each reading is its own page.evaluate and the waiting goes
    through the page's own timer, so Playwright keeps serving the page meanwhile."""
    def read():
        value = page.evaluate('(path) => api(path)', path)
        return value.get('job') if isinstance(value, dict) and 'job' in value and 'state' not in value else value
    return wait_job(read, what, timeout, sleep=lambda seconds: page.wait_for_timeout(int(seconds * 1000)), **options)


def wait_js(page, expression, arg=None, timeout=30000, debug=None):
    """Return the first truthy value of `expression` (a JS function, as for page.evaluate)
    evaluated in `page` with `arg`; TimeoutError after `timeout` milliseconds, with the value
    of the `debug` expression (what the page showed then) when one is given."""
    deadline = time.monotonic() + timeout / 1000
    while True:
        value = page.evaluate(expression, arg)
        if value:
            return value
        if time.monotonic() >= deadline:
            seen = ''
            if debug:
                try:
                    seen = ' · the page: %r' % (page.evaluate(debug),)
                except Exception as error:  # the page itself may be what failed
                    seen = ' · the page could not be read: %s' % error
            raise TimeoutError('condition not met within %d ms: %s%s' % (timeout, expression[:200], seen))
        page.wait_for_timeout(POLL_MS)
