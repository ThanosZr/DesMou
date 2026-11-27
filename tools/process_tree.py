"""Cross-platform process-tree sampler for A4/OPT-030 evidence (Linux, Windows, macOS).

The earlier samplers summed Chromium RSS from `ps` (not available on Windows) or only
counted browser processes, and `resource.getrusage` (pdf_stress) does not exist on
Windows. This sampler walks the descendants of given root PIDs with psutil, classifies
each process by role (browser, renderer, renderer:extension, renderer:top_chrome (the
browser's own WebUI, e.g. the omnibox popup), gpu, utility:<service>, zygote, crashpad, the
DesMou PDF workers, the Playwright driver, ...) from its executable name and its
Chromium `--type=` / `--utility-sub-type=` switches, and reports per-role counts and
memory. Only roles, counts and sizes are reported; never command lines, paths or
arguments (they could contain the session fragment of the app URL).

Memory fields (KiB) and what they mean:
- rss: resident set (Linux/macOS RSS, Windows working set). Shared pages are counted in
  every process, so the sum over a Chromium tree over-states real use; compare
  relatively.
- uss: memory unique to the process (Linux, Windows; macOS usually denied for other
  processes). The sum does not double count.
- pss: proportional set size (Linux only); the sum approximates the tree's real use.
- private: Windows private (commit) bytes.
A field is None when the platform or permissions do not provide it for every process.
"""
import os
import sys
import threading
import time

import psutil

_BROWSER = ('chrome', 'chromium', 'headless_shell', 'msedge', 'brave')
_PDF_WORKERS = ('pdf_worker.py', 'pdf_wasm_worker.py')


def _switch(cmdline, name):
    prefix = '--' + name + '='
    return next((a[len(prefix):] for a in cmdline if a.startswith(prefix)), None)


def role(proc):
    """Role of one process; raises psutil errors for vanished/denied processes."""
    name = proc.name().lower()
    cmdline = proc.cmdline()
    if any(b in name for b in _BROWSER):
        kind = _switch(cmdline, 'type')
        if kind is None:
            return 'browser'
        if kind == 'utility':
            sub = _switch(cmdline, 'utility-sub-type') or 'unknown'
            return 'utility:' + sub.split('.')[0]
        if kind == 'renderer':
            if '--extension-process' in cmdline:
                return 'renderer:extension'
            # Chromium's own browser UI drawn as WebUI (e.g. the omnibox popup), not a page.
            return 'renderer:top_chrome' if '--top-chrome-webui' in cmdline else 'renderer'
        return {'gpu-process': 'gpu', 'crashpad-handler': 'crashpad'}.get(kind, kind)
    if 'python' in name or name.startswith('py'):
        if any(a.endswith(_PDF_WORKERS) for a in cmdline):
            return 'pdf_worker'
        return 'python'
    if name.startswith('node'):
        return 'driver'
    return 'other'


def _walk(roots):
    seen, procs = set(), []
    for root in roots:
        try:
            parent = psutil.Process(root)
            family = [parent, *parent.children(recursive=True)]
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        for p in family:
            if p.pid not in seen:
                seen.add(p.pid)
                procs.append(p)
    return procs


FIELDS = ('rss', 'uss', 'pss', 'private')
NON_BROWSER = frozenset({'python', 'pdf_worker', 'driver', 'other'})


def sample(roots, full=True, include=None):
    """One snapshot of the trees under `roots` (PIDs). `include` filters roles.

    full=True also reads uss/pss (slower: Linux reads smaps); use full=False in
    high-frequency peak sampling. Per-role and total KiB for every field; a field is
    None (per role and in total) if any process in it could not be measured.
    """
    available = {'rss': True, 'uss': full, 'pss': full and sys.platform.startswith('linux'), 'private': os.name == 'nt'}
    counts, per = {}, {f: {} for f in FIELDS}
    denied = 0
    for p in _walk(roots):
        try:
            r = role(p)
            if include is not None and r not in include:
                continue
            info = p.memory_info()
            extra = None
            if full:
                try:
                    extra = p.memory_full_info()
                except psutil.AccessDenied:
                    extra = None
        except psutil.NoSuchProcess:
            continue
        except psutil.AccessDenied:
            denied += 1
            continue
        counts[r] = counts.get(r, 0) + 1
        values = {'rss': info.rss, 'private': getattr(info, 'private', None),
                  'uss': getattr(extra, 'uss', None), 'pss': getattr(extra, 'pss', None)}
        for f in FIELDS:
            if not available[f]:
                continue
            old = per[f].get(r, 0)
            per[f][r] = None if old is None or values[f] is None else old + values[f] // 1024
    out = {'processes': sum(counts.values()), 'by_role': dict(sorted(counts.items())), 'denied': denied}
    for f in FIELDS:
        if not available[f]:
            out[f + '_kib'] = out[f + '_by_role_kib'] = None
            continue
        out[f + '_by_role_kib'] = dict(sorted(per[f].items()))
        out[f + '_kib'] = None if any(v is None for v in per[f].values()) else sum(per[f].values())
    return out


def subtotal(snapshot, keep):
    """Count and KiB totals of the roles for which keep(role) is true."""
    roles = [r for r in snapshot['by_role'] if keep(r)]
    out = {'processes': sum(snapshot['by_role'][r] for r in roles)}
    for f in FIELDS:
        per = snapshot[f + '_by_role_kib']
        values = None if per is None else [per.get(r) for r in roles]
        out[f + '_kib'] = None if values is None or any(v is None for v in values) else sum(values)
    return out


def browser_subtotal(snapshot):
    return subtotal(snapshot, lambda r: r not in NON_BROWSER)


def delta(before, after):
    """Per-role process count difference (after - before), zero entries omitted."""
    roles = set(before['by_role']) | set(after['by_role'])
    return {r: after['by_role'].get(r, 0) - before['by_role'].get(r, 0) for r in sorted(roles)
            if after['by_role'].get(r, 0) != before['by_role'].get(r, 0)}


class PeakSampler:
    """Background sampler of peak tree RSS, peak per-role count and peak single-process
    RSS per role, every `interval` seconds (RSS only, so it stays cheap on Windows)."""

    def __init__(self, roots, interval=.05, include=None):
        self.roots, self.interval, self.include = list(roots), interval, include
        self.stop = threading.Event()
        self.samples = 0
        self.peak = {'tree_rss_kib': 0, 'count_by_role': {}, 'single_rss_by_role_kib': {}}
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self.stop.is_set():
            counts, total = {}, 0
            for p in _walk(self.roots):
                try:
                    r = role(p)
                    if self.include is not None and r not in self.include:
                        continue
                    rss = p.memory_info().rss // 1024
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                counts[r] = counts.get(r, 0) + 1
                total += rss
                single = self.peak['single_rss_by_role_kib']
                single[r] = max(single.get(r, 0), rss)
            for r, n in counts.items():
                self.peak['count_by_role'][r] = max(self.peak['count_by_role'].get(r, 0), n)
            self.peak['tree_rss_kib'] = max(self.peak['tree_rss_kib'], total)
            self.samples += 1
            self.stop.wait(self.interval)

    def __enter__(self):
        self.started = time.perf_counter()
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join()
        self.peak['samples'] = self.samples
        self.peak['interval_ms'] = round(self.interval * 1000)
        self.peak['count_by_role'] = dict(sorted(self.peak['count_by_role'].items()))
        self.peak['single_rss_by_role_kib'] = dict(sorted(self.peak['single_rss_by_role_kib'].items()))


if __name__ == '__main__':
    import json
    print(json.dumps(sample([os.getpid()])))
