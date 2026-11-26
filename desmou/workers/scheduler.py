"""Bounded cooperative scheduler for trusted, registered handlers only."""
import json
import threading
import time
import uuid
from collections import OrderedDict

TERMINAL = {'succeeded', 'failed', 'cancelled', 'timed_out', 'stale'}


class Busy(Exception):
    pass


class JobContext:
    def __init__(self, scheduler, job):
        self._scheduler, self._job = scheduler, job

    def checkpoint(self, progress=None):
        with self._scheduler.cv:
            j = self._job
            self._scheduler._expire(j)
            if j['reason']:
                raise InterruptedError()
            if progress is not None:
                j['progress'] = max(j['progress'], min(100, int(progress)))
                j['seq'] += 1

    def commit(self, action):
        """Last, short transactional commit; cancellation wins until this boundary."""
        with self._scheduler.cv:
            self.checkpoint()
            if self._job.get('sealed'):
                raise RuntimeError('job already committed')
            action()
            self._job['sealed'] = True

    def wait(self, seconds):
        self._job['event'].wait(seconds)
        self.checkpoint()


class Scheduler:
    def __init__(self, handlers, workers=2, queue_limit=16, history=64, resources=256):
        if min(workers, queue_limit, history, resources) < 1:
            raise ValueError('invalid limits')
        self.handlers = dict(handlers)
        self.workers, self.queue_limit = workers, queue_limit
        self.history, self.resources = history, resources
        self.cv = threading.Condition()
        self.jobs, self.revisions = OrderedDict(), {}
        self.pending, self.threads = [], []
        self.closing = False
        self.active = 0

    def submit(self, kind, resource, revision, payload, priority=1, timeout=10):
        if (kind not in self.handlers or not isinstance(resource, str) or not 0 < len(resource) <= 128
                or type(revision) is not int or not 0 <= revision <= 2**53-1
                or type(priority) is not int or priority not in (0, 1, 2)
                or type(timeout) not in (int, float) or not 0 < timeout <= 60):
            raise ValueError('invalid job')
        snapshot = json.dumps(payload, allow_nan=False).encode()
        if len(snapshot) > 16384:
            raise ValueError('input limit')
        with self.cv:
            self._sweep()
            if self.closing or len(self.pending) >= self.queue_limit:
                raise Busy('queue unavailable')
            if resource not in self.revisions and len(self.revisions) >= self.resources:
                raise Busy('resource limit')
            old = self.revisions.get(resource, -1)
            if revision < old:
                raise ValueError('stale revision')
            self.revisions[resource] = revision
            if revision > old:
                for j in self.jobs.values():
                    if j['resource'] == resource and j['revision'] < revision:
                        self._request_stop(j, 'stale')
            now = time.monotonic()
            key = uuid.uuid4().hex
            j = dict(id=key, kind=kind, resource=resource, revision=revision, snapshot=snapshot,
                     priority=priority, created=now, deadline=now+timeout, state='queued',
                     reason=None, event=threading.Event(), progress=0, seq=0, result=None)
            self.jobs[key] = j
            self.pending.append(j)
            if len(self.threads) < self.workers and len(self.pending)+self.active > len(self.threads):
                t = threading.Thread(target=self._worker, name='desmou-job', daemon=True)
                self.threads.append(t)
                t.start()
            self._trim()
            self.cv.notify_all()
            return key

    def _finish(self, j, state, result=None):
        if j['state'] in TERMINAL:
            return
        j.update(state=state, result=result, snapshot=None, seq=j['seq']+1)
        if state == 'succeeded':
            j['progress'] = 100

    def _request_stop(self, j, reason):
        if j['state'] in TERMINAL or j['reason'] or j.get('sealed'):
            return
        j['reason'] = reason
        j['event'].set()
        if j['state'] == 'queued':
            self.pending.remove(j)
            self._finish(j, reason)
        else:
            j.update(state='cancelling', seq=j['seq']+1)

    def _expire(self, j):
        if time.monotonic() >= j['deadline']:
            self._request_stop(j, 'timed_out')

    def _sweep(self):
        for j in self.jobs.values():
            self._expire(j)
        self._trim()

    def _trim(self):
        done = [key for key, j in self.jobs.items() if j['state'] in TERMINAL]
        for key in done[:-self.history]:
            del self.jobs[key]

    def status(self, key):
        with self.cv:
            self._sweep()
            j = self.jobs[key]
            state = j['state']
            # Never expose an old successful result after a newer revision is admitted.
            current = self.revisions[j['resource']] == j['revision']
            out = {k: j[k] for k in ('id', 'kind', 'resource', 'revision', 'progress', 'seq')}
            out.update(state=state, current=current, result=json.loads(j['result']) if current and state == 'succeeded' else None)
            return out

    def cancel(self, key):
        with self.cv:
            self._sweep()
            self._request_stop(self.jobs[key], 'cancelled')
            self.cv.notify_all()
            return self.status(key)

    def _worker(self):
        while True:
            with self.cv:
                self._sweep()
                while not self.pending:
                    if self.closing:
                        return
                    self.cv.wait()
                    self._sweep()
                now = time.monotonic()
                # Aging promotes waiting jobs to the same priority, then FIFO.
                j = min(self.pending, key=lambda x: (max(0, x['priority']-int((now-x['created'])/0.5)), x['created']))
                self.pending.remove(j)
                j.update(state='running', seq=j['seq']+1)
                self.active += 1
            result, state = None, 'failed'
            try:
                ctx = JobContext(self, j)
                ctx.checkpoint()
                result = json.dumps(self.handlers[j['kind']](json.loads(j['snapshot']), ctx), allow_nan=False)
                if len(result.encode()) > 16384:
                    raise ValueError('result limit')
                state = 'succeeded'
            except BaseException:
                # No exception payloads/private inputs in status or logs.
                pass
            finally:
                with self.cv:
                    self._expire(j)
                    self._finish(j, j['reason'] or state, result if not j['reason'] and state == 'succeeded' else None)
                    self.active -= 1
                    self._trim()
                    self.cv.notify_all()

    def close(self, timeout=5):
        with self.cv:
            self.closing = True
            for j in self.jobs.values():
                self._request_stop(j, 'cancelled')
            self.cv.notify_all()
        end = time.monotonic()+timeout
        for t in self.threads:
            t.join(max(0, end-time.monotonic()))
        return not any(t.is_alive() for t in self.threads)


def demo(payload, ctx):
    """Synthetic, bounded workload; no filesystem, network or user code."""
    steps = payload['steps']
    if type(steps) is not int or not 1 <= steps <= 200:
        raise ValueError('invalid steps')
    for i in range(steps):
        ctx.wait(0.02)
        ctx.checkpoint((i+1)*100//steps)
    return {'steps': steps}
